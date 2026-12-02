<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import AppIcon from "./AppIcon.vue";
import ArticleAnalysis from "./ArticleAnalysis.vue";
import {
  companyById,
  getArticleContent,
  shortDate,
} from "../services/newsService.js";
import { useWorkspace } from "../composables/useWorkspace.js";
const props = defineProps({
  article: { type: Object, default: null },
  initialTab: { type: String, default: "reading" },
});
const emit = defineEmits(["close"]);
const dialog = ref(null);
const tab = ref("reading");
const translated = ref(false);
const analysis = ref(null);
const articleBody = ref("");
const contentError = ref("");
const readerArticle = computed(() =>
  articleBody.value ? { ...props.article, content: articleBody.value } : props.article
);
let contentRequest;
const { toggleSaved, isSaved } = useWorkspace();

async function loadContent() {
  const controller = new AbortController();
  contentRequest?.abort();
  contentRequest = controller;
  contentError.value = "";
  try {
    const content = await getArticleContent(props.article.id, controller.signal);
    if (!controller.signal.aborted) articleBody.value = content;
  } catch (error) {
    if (!controller.signal.aborted) contentError.value = error.message;
  }
}

onBeforeUnmount(() => contentRequest?.abort());
const tabs = [
  { id: "reading", label: "新聞閱讀" },
  { id: "analysis", label: "NLP 分析" },
];
function selectTab(id, focus = false) {
  tab.value = id;
  if (focus) nextTick(() => dialog.value?.querySelector('[aria-selected="true"]')?.focus());
}
function moveTab(event) {
  if (event.key === "Home") selectTab("reading", true);
  else if (event.key === "End") selectTab("analysis", true);
  else selectTab(tab.value === "reading" ? "analysis" : "reading", true);
}
function showTranslation() {
  translated.value = true;
  selectTab("reading", true);
}
watch(
  () => props.article,
  async (value) => {
    contentRequest?.abort();
    analysis.value = null;
    articleBody.value = "";
    contentError.value = "";
    if (value) {
      tab.value = props.initialTab;
      translated.value = false;
      if (!value.content) void loadContent();
      await nextTick();
      if (props.article === value) {
        if (!dialog.value.open) dialog.value.showModal();
        dialog.value.scrollTop = 0;
      }
    } else if (dialog.value?.open) dialog.value.close();
  }
);
</script>

<template>
  <dialog
    ref="dialog"
    class="article-dialog"
    aria-labelledby="article-detail-title"
    @close="emit('close')"
    @click="
      (event) => {
        if (event.target === dialog) dialog.close();
      }
    "
  >
    <div v-if="article" class="reader-shell">
      <div class="reader-topline">
        <div class="article-meta">
          <strong>{{ article.source }}</strong>
          <time :datetime="article.publishedAt">{{ article.publishedAt.slice(0, 4) }}/{{ shortDate(article.publishedAt, true) }}</time>
          <span>{{ article.category }}</span>
        </div>
        <button class="icon-button" type="button" aria-label="關閉新聞" @click="dialog.close()"><AppIcon name="close" /></button>
      </div>
      <div class="reader-head">
        <h2 id="article-detail-title" :lang="tab === 'reading' && translated ? 'zh-Hant' : article.sourceLanguage">
          {{ tab === 'reading' && translated && analysis?.translation?.title ? analysis.translation.title : article.title }}
        </h2>
        <div class="reader-actions">
          <button class="text-link" type="button" :aria-pressed="isSaved(article.id)" @click="toggleSaved(article.id)">
            <AppIcon name="bookmark" :size="16" />{{ isSaved(article.id) ? "已收藏" : "收藏新聞" }}
          </button>
          <a class="text-link" :href="article.url" target="_blank" rel="noopener noreferrer">
            查看來源原文<AppIcon name="external" :size="14" />
          </a>
        </div>
      </div>
      <div class="reader-tabs" role="tablist" aria-label="新聞閱讀模式">
        <button v-for="item in tabs" :id="`reader-tab-${item.id}`" :key="item.id" type="button" role="tab"
          :aria-selected="tab === item.id" :aria-controls="`reader-panel-${item.id}`" :tabindex="tab === item.id ? 0 : -1"
          @click="selectTab(item.id)" @keydown.right.prevent="moveTab" @keydown.left.prevent="moveTab"
          @keydown.home.prevent="moveTab" @keydown.end.prevent="moveTab">{{ item.label }}</button>
      </div>
      <div v-if="!readerArticle.content" class="reader-content">
        <p v-if="contentError" role="alert">{{ contentError }}</p>
        <button v-if="contentError" type="button" class="button" @click="loadContent">重新載入內文</button>
        <p v-else role="status">正在載入新聞內文…</p>
      </div>
      <div v-show="tab === 'reading'" id="reader-panel-reading" class="reader-content" role="tabpanel" aria-labelledby="reader-tab-reading" tabindex="0">
        <template v-if="readerArticle.content">
          <div v-if="analysis?.summary || article.summary?.length" class="reader-digest">
            <h3>{{ analysis?.summary ? "中文摘要" : "樣本重點句" }}</h3>
            <p v-if="analysis?.summary">{{ analysis.summary }}</p>
            <ul v-else><li v-for="sentence in article.summary" :key="sentence">{{ sentence }}</li></ul>
          </div>
          <div class="reading-toolbar">
            <h3>新聞內文</h3>
            <div v-if="analysis?.translation?.text" class="language-switch" role="group" aria-label="閱讀語言">
              <button type="button" :aria-pressed="!translated" @click="translated = false">原文</button>
              <button type="button" :aria-pressed="translated" @click="translated = true">繁體中文</button>
            </div>
            <button v-else-if="article.sourceLanguage === 'en' && !analysis" class="text-link" type="button" @click="selectTab('analysis', true)">翻譯與分析<AppIcon name="chevron" :size="14" /></button>
          </div>
          <p v-if="article.contentType === 'excerpt'" class="excerpt-notice">本篇僅收錄節錄內容，全文可至來源網站閱讀。</p>
          <p v-for="(paragraph, index) in (translated && analysis?.translation?.text || readerArticle.content).split(/\n+/).filter(Boolean)"
            :key="index" :lang="translated ? 'zh-Hant' : article.sourceLanguage" class="reader-paragraph">{{ paragraph }}</p>
        </template>
      </div>
      <div v-show="tab === 'analysis'" id="reader-panel-analysis" class="reader-content" role="tabpanel" aria-labelledby="reader-tab-analysis" tabindex="0">
        <template v-if="readerArticle.content">
          <ArticleAnalysis :key="article.id" :article="readerArticle" @analyzed="analysis = $event" @read-translation="showTranslation" />
          <div v-if="article.companyIds?.length" class="related-companies">
            <strong>相關公司（樣本標籤）</strong>
            <RouterLink v-for="id in article.companyIds" :key="id" :to="{ path: '/companies', query: { company: id } }" class="company-link" @click="dialog.close()">{{ companyById(id)?.name }}</RouterLink>
          </div>
        </template>
      </div>
    </div>
  </dialog>
</template>
