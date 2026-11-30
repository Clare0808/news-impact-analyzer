<script setup>
import { computed, onBeforeUnmount, ref } from "vue";
import { analyzeArticle, fetchSpeech, fetchWordCloud, sentimentLabels } from "../services/newsService.js";

const props = defineProps({ article: { type: Object, required: true } });
const emit = defineEmits(["analyzed"]);
const result = ref(null);
const busy = ref(false);
const error = ref("");
const cloudUrl = ref("");
const cloudStatus = ref("");
const audioUrl = ref("");
const speechBusy = ref(false);
const speechError = ref("");
const controller = new AbortController();
const entityLabels = { person: "人", event: "事", time: "時", place: "地", thing: "物" };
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

  if (!Object.keys(result.value.frequencies).length) return;
  cloudStatus.value = "正在產生文字雲…";
  try {
    const image = await fetchWordCloud(result.value.frequencies, controller.signal);
    if (controller.signal.aborted) return;
    cloudUrl.value = URL.createObjectURL(image);
    cloudStatus.value = "";
  } catch (failure) {
    if (!controller.signal.aborted) cloudStatus.value = failure.message;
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
  <section v-if="!result" :aria-busy="busy">
    <button class="button analysis-button" type="button" :aria-disabled="busy" @click="!busy && runAnalysis()">
      {{ busy ? "正在分析新聞…" : "使用 Azure 分析這篇新聞" }}
    </button>
    <p v-if="busy" class="reader-footnote" role="status">正在擷取關鍵資訊並比對新聞原句。</p>
    <p v-if="error" class="reader-footnote" role="alert">{{ error }}</p>
  </section>
  <section v-else class="azure-analysis" aria-label="Azure 新聞分析">
    <div class="analysis-row">
      <strong>文字情緒</strong>
      <span class="sentiment-pill" :class="result.sentiment">
        <span></span>{{ sentimentLabels[result.sentiment] }}
      </span>
    </div>
    <div v-for="(label, category) in entityLabels" :key="category" class="analysis-row">
      <strong>{{ label }}</strong>
      <div class="article-tags">
        <span v-for="entity in result.entities.filter((item) => item.category === category)"
          :key="entity.text" class="keyword-tag">{{ entity.text }}</span>
        <span v-if="!result.entities.some((item) => item.category === category)" class="muted">未擷取到</span>
      </div>
    </div>
    <section v-if="result.summary || result.observations.length" class="analysis-section">
      <h3>市場影響與觀察重點</h3>
      <p v-if="!result.observations.length" class="reader-footnote">目前的新聞內容不足以判斷價格影響。</p>
      <article v-for="(item, index) in result.observations" :key="index" class="market-observation">
        <strong>{{ item.target }} · {{ item.status === "reported" ? "報導所述" : "可能影響" }} · {{ directionLabels[item.direction] }}</strong>
        <p>{{ item.explanation }}</p>
        <blockquote>{{ item.quote }}</blockquote>
        <p v-if="item.watch_for"><strong>可追蹤</strong> {{ item.watch_for }}</p>
      </article>
    </section>
    <details v-if="result.translation" class="analysis-section">
      <summary>繁體中文翻譯</summary>
      <p v-if="result.translation.title"><strong>{{ result.translation.title }}</strong></p>
      <p class="reader-paragraph translated-text">{{ result.translation.text }}</p>
    </details>
    <details v-if="result.sentences.length" class="analysis-section">
      <summary>逐句情緒</summary>
      <ul class="sentence-sentiment">
        <li v-for="item in result.sentences" :key="item.id">
          <strong>{{ sentimentLabels[item.sentiment] }}</strong> {{ item.text }}
        </li>
      </ul>
    </details>
    <section v-if="Object.keys(result.frequencies).length" class="analysis-section">
      <h3>文字雲</h3>
      <div class="article-tags">
        <span v-for="(count, term) in result.frequencies" :key="term" class="keyword-tag">{{ term }} × {{ count }}</span>
      </div>
      <p v-if="cloudStatus" class="reader-footnote" role="status">{{ cloudStatus }}</p>
      <img v-if="cloudUrl" class="word-cloud" :src="cloudUrl" alt="依上方關鍵詞出現次數繪製的文字雲" width="800" height="420">
    </section>
    <section v-if="narration" class="analysis-section">
      <button v-if="!audioUrl" class="button analysis-button" type="button" :aria-disabled="speechBusy" @click="!speechBusy && makeAudio()">
        {{ speechBusy ? "正在產生語音…" : result.summary ? "產生摘要語音" : "產生新聞語音" }}
      </button>
      <audio v-else class="news-audio" :src="audioUrl" controls aria-label="新聞語音"></audio>
      <p v-if="speechError" class="reader-footnote" role="alert">{{ speechError }}</p>
    </section>
    <p v-for="warning in result.warnings" :key="warning.feature" class="reader-footnote" role="status">{{ warning.message }}</p>
  </section>
</template>

<style scoped>
.analysis-button { min-height: 44px; }
.analysis-button[aria-disabled="true"] { cursor: progress; }
.analysis-section { margin-top: 20px; }
.analysis-section h3 { margin: 0 0 10px; font-size: 1rem; }
.analysis-section summary { min-height: 44px; padding-block: 10px; cursor: pointer; font-weight: 650; }
.market-observation { padding: 12px; margin-bottom: 10px; background: var(--surface-soft); border-radius: 8px; overflow-wrap: anywhere; }
.market-observation p { margin: 8px 0; }
.market-observation blockquote { margin: 8px 0; padding-inline-start: 10px; border-inline-start: 3px solid var(--line); }
.sentence-sentiment { padding-inline-start: 24px; }
.sentence-sentiment li { margin-bottom: 8px; }
.translated-text { white-space: pre-line; }
.word-cloud, .news-audio { display: block; margin-top: 10px; width: 100%; }
.word-cloud { height: auto; border-radius: 8px; }
</style>
