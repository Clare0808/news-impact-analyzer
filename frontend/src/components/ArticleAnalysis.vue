<script setup>
import { computed, onBeforeUnmount, ref } from "vue";
import AppIcon from "./AppIcon.vue";
import { analyzeArticle, fetchSpeech, fetchWordCloud, sentimentLabels } from "../services/newsService.js";

const props = defineProps({ article: { type: Object, required: true } });
const emit = defineEmits(["analyzed", "read-translation"]);
const result = ref(null);
const busy = ref(false);
const error = ref("");
const cloudUrl = ref("");
const cloudBusy = ref(false);
const cloudError = ref("");
const audioUrl = ref("");
const speechBusy = ref(false);
const speechError = ref("");
const controller = new AbortController();
const entityLabels = { person: "人物", event: "事件", time: "時間", place: "地點", thing: "事物" };
const entityGroups = computed(() => Object.entries(entityLabels)
  .map(([key, label]) => ({ key, label, items: result.value.entities.filter(item => item.category === key) }))
  .filter(group => group.items.length));
const directionLabels = { up: "上漲", down: "下跌", mixed: "多空因素並存", unclear: "走勢待觀察" };
const narration = computed(() => {
  if (!result.value) return "";
  return result.value.summary || result.value.translation?.text
    || (result.value.source_language.startsWith("zh") ? props.article.content : "");
});

onBeforeUnmount(() => {
  controller.abort();
  if (cloudUrl.value) URL.revokeObjectURL(cloudUrl.value);
  if (audioUrl.value) URL.revokeObjectURL(audioUrl.value);
});

async function runAnalysis() {
  busy.value = true;
  error.value = "";
  try {
    const data = await analyzeArticle(props.article, controller.signal);
    if (controller.signal.aborted) return;
    result.value = data;
    emit("analyzed", data);
  } catch (failure) {
    if (!controller.signal.aborted) error.value = failure.message;
    return;
  } finally {
    busy.value = false;
  }

  if (Object.keys(result.value.frequencies).length) void loadCloud();
}

async function loadCloud() {
  cloudBusy.value = true;
  cloudError.value = "";
  try {
    const image = await fetchWordCloud(result.value.frequencies, controller.signal);
    if (!controller.signal.aborted) cloudUrl.value = URL.createObjectURL(image);
  } catch (failure) {
    if (!controller.signal.aborted) cloudError.value = failure.message;
  } finally {
    cloudBusy.value = false;
  }
}
async function makeAudio() {
  speechBusy.value = true;
  speechError.value = "";
  try {
    const text = Array.from(narration.value).slice(0, 2000).join("");
    const audio = await fetchSpeech(text, controller.signal);
    if (!controller.signal.aborted) audioUrl.value = URL.createObjectURL(audio);
  } catch (failure) {
    if (!controller.signal.aborted) speechError.value = failure.message;
  } finally {
    speechBusy.value = false;
  }
}
</script>

<template>
  <section v-if="!result" class="analysis-start">
    <h3>分析這篇新聞</h3>
    <p>產生中文摘要、文字情緒、人事時地物、文字雲與市場觀察。外語報導可翻成繁體中文，分析後也可聆聽中文語音。</p>
    <button class="button primary" type="button" :aria-disabled="busy" @click="!busy && runAnalysis()">
      {{ busy ? "正在分析…" : error ? "重新分析" : "開始 Azure 分析" }}
    </button>
    <p v-if="busy" role="status">正在處理新聞內文…</p>
    <p v-if="error" role="alert">{{ error }}</p>
  </section>
  <section v-else class="azure-analysis" aria-label="Azure 新聞分析">
    <p v-for="warning in result.warnings" :key="warning.feature" class="excerpt-notice" role="status">{{ warning.message }}</p>
    <div v-if="result.summary || narration || result.translation?.text" class="reader-digest">
      <h3 v-if="result.summary">中文摘要</h3>
      <p v-if="result.summary">{{ result.summary }}</p>
      <div class="analysis-tools">
        <button v-if="narration && !audioUrl" class="button" type="button" :aria-disabled="speechBusy" @click="!speechBusy && makeAudio()">
          {{ speechBusy ? "正在產生語音…" : result.summary ? "產生摘要語音" : "產生新聞語音" }}
        </button>
        <button v-if="result.translation?.text" class="text-link" type="button" @click="$emit('read-translation')">閱讀繁中譯文<AppIcon name="chevron" :size="14" /></button>
      </div>
      <audio v-if="audioUrl" class="news-audio" :src="audioUrl" controls aria-label="新聞語音"></audio>
      <p v-if="speechError" role="alert">{{ speechError }}</p>
    </div>
    <section class="analysis-section">
      <div class="analysis-heading"><h3>文字情緒</h3><span class="sentiment-pill" :class="result.sentiment"><span></span>{{ sentimentLabels[result.sentiment] }}</span></div>
      <details v-if="result.sentences.length">
        <summary>逐句情緒（{{ result.sentences.length }}）</summary>
        <ul class="sentence-sentiment">
          <li v-for="item in result.sentences" :key="item.id"><span class="sentiment-pill" :class="item.sentiment">{{ sentimentLabels[item.sentiment] }}</span><span>{{ item.text }}</span></li>
        </ul>
      </details>
    </section>
    <section class="analysis-section">
      <h3>人事時地物</h3>
      <dl v-if="entityGroups.length" class="entity-list">
        <div v-for="group in entityGroups" :key="group.key">
          <dt>{{ group.label }}</dt><dd class="article-tags"><span v-for="entity in group.items" :key="entity.text" class="keyword-tag">{{ entity.text }}</span></dd>
        </div>
      </dl>
      <p v-else class="muted">本篇未擷取到實體。</p>
    </section>
    <section class="analysis-section">
      <h3>關鍵詞與文字雲</h3>
      <template v-if="Object.keys(result.frequencies).length">
        <p v-if="cloudBusy" role="status">正在產生文字雲…</p>
        <div v-if="cloudError"><p role="alert">{{ cloudError }}</p><button class="text-link" type="button" @click="loadCloud">重試文字雲</button></div>
        <img v-if="cloudUrl" class="word-cloud" :src="cloudUrl" alt="依本篇新聞關鍵詞出現次數繪製的文字雲" width="800" height="420" />
        <details><summary>查看關鍵詞次數</summary><div class="article-tags">
          <span v-for="(count, term) in result.frequencies" :key="term" class="keyword-tag">{{ term }} × {{ count }}</span>
        </div></details>
      </template>
      <p v-else class="muted">本篇沒有可用的關鍵詞。</p>
    </section>
    <section class="analysis-section">
      <h3>市場觀察</h3>
      <p v-if="!result.observations.length" class="muted">本篇沒有可呈現的市場觀察。</p>
      <article v-for="(item, index) in result.observations" :key="index" class="market-observation">
        <small>{{ item.status === "reported" ? "報導所述" : "可能影響" }}</small>
        <h4>{{ item.target }} · {{ directionLabels[item.direction] }}</h4>
        <p>{{ item.explanation }}</p>
        <blockquote><strong>原文依據</strong>{{ item.quote }}</blockquote>
        <p v-if="item.watch_for"><strong>後續觀察</strong> {{ item.watch_for }}</p>
      </article>
    </section>
  </section>
</template>

<style scoped>
.analysis-start { border-radius: 14px; padding: 22px; background: var(--surface-soft); }
.analysis-start p, .analysis-section p { line-height: 1.8; color: var(--muted); font-size: .94rem; }
.analysis-start p { margin: 8px 0 14px; }
.analysis-start [role], .reader-digest [role] { margin: 10px 0 0; }
button[aria-disabled="true"] { cursor: progress; opacity: .8; }
.analysis-tools, .analysis-heading { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.reader-digest p + .analysis-tools { margin-top: 14px; }
.analysis-section { padding-block: 20px; border-bottom: 1px solid var(--line); }
.analysis-section:last-child { border: 0; }
.analysis-section > h3 { margin-bottom: 10px; }
.analysis-section summary { padding-block: 12px; color: var(--green); font-size: .9rem; }
.entity-list { display: grid; gap: 10px; margin: 12px 0 0; }
.entity-list > div { display: grid; grid-template-columns: 3em 1fr; align-items: baseline; gap: 12px; }
.entity-list dt { color: var(--muted); font-size: .9rem; }
.entity-list dd { margin: 0; overflow-wrap: anywhere; min-width: 0; }
.market-observation { padding: 16px; margin-top: 12px; background: var(--surface-soft); border-radius: 12px; overflow-wrap: anywhere; }
.market-observation small { color: var(--green); }
.market-observation h4 { margin: 4px 0 8px; font-size: 1rem; }
.market-observation blockquote { margin: 12px 0; padding-left: 12px; border-left: 2px solid var(--sage); line-height: 1.65; }
.market-observation blockquote strong { display: block; font-size: .8rem; color: var(--muted); }
.sentence-sentiment { list-style: none; margin: 0; padding: 0; }
.sentence-sentiment li { display: flex; gap: 9px; align-items: baseline; padding-block: 6px; line-height: 1.7; overflow-wrap: anywhere; }
.word-cloud, .news-audio { display: block; margin-top: 10px; width: 100%; }
.word-cloud { height: auto; border-radius: 10px; }
</style>
