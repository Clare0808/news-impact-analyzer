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
const props = defineProps({ article: { type: Object, default: null } });
const emit = defineEmits(["close"]);
const dialog = ref(null);
const tab = ref("summary");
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
function moveTab(event) {
  const tabs = ["summary", "content", "analysis"];
  const index = tabs.indexOf(tab.value);
  const next =
    event.key === "Home"
      ? 0
      : event.key === "End"
      ? 2
      : (index + (event.key === "ArrowLeft" ? -1 : 1) + 3) % 3;
  const list = event.currentTarget.parentElement;
  tab.value = tabs[next];
  nextTick(() => list.querySelector('[aria-selected="true"]')?.focus());
}
watch(
  () => props.article,
  async (value) => {
    contentRequest?.abort();
    analysis.value = null;
    articleBody.value = "";
    contentError.value = "";
    if (value) {
      tab.value = "summary";
      if (!value.content) void loadContent();
      await nextTick();
      if (props.article === value && !dialog.value.open) dialog.value.showModal();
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
    <template v-if="article">
      <div class="dialog-header">
        <span class="eyebrow"
          >NEWS READER <span v-if="analysis" class="inline-demo">Azure 分析</span></span
        ><button
          class="icon-button"
          type="button"
          aria-label="關閉新聞"
          @click="dialog.close()"
        >
          <AppIcon name="close" />
        </button>
      </div>
      <div class="article-meta">
        <span class="source-label">{{ article.source }}</span
        ><span>·</span
        ><time :datetime="article.publishedAt"
          >{{ article.publishedAt.slice(0, 4) }}/{{ shortDate(article.publishedAt, true) }}</time
        ><span class="category-label">{{ article.category }}</span>
      </div>
      <h2 id="article-detail-title">{{ article.title }}</h2>
      <div class="reader-actions">
        <button
          class="button"
          type="button"
          :aria-pressed="isSaved(article.id)"
          @click="toggleSaved(article.id)"
        >
          <AppIcon name="bookmark" :size="17" />{{
            isSaved(article.id) ? "已收藏" : "收藏新聞"
          }}</button
        ><a
          class="button"
          :href="article.url"
          target="_blank"
          rel="noopener noreferrer"
          >閱讀來源原文<AppIcon name="external" :size="16"
        /></a>
      </div>
      <div class="reader-tabs" role="tablist" aria-label="新聞閱讀模式">
        <button
          v-for="item in [
            { id: 'summary', label: '重點整理' },
            { id: 'content', label: '新聞內容' },
            { id: 'analysis', label: 'NLP 分析' },
          ]"
          :id="`reader-tab-${item.id}`"
          :key="item.id"
          type="button"
          role="tab"
          :aria-selected="tab === item.id"
          :aria-controls="`reader-panel-${item.id}`"
          @click="tab = item.id"
          @keydown.right.prevent="moveTab"
          @keydown.left.prevent="moveTab"
          @keydown.home.prevent="moveTab"
          @keydown.end.prevent="moveTab"
          :tabindex="tab === item.id ? 0 : -1"
        >
          {{ item.label }}
        </button>
      </div>
      <div v-if="!readerArticle.content" class="reader-content">
        <p v-if="contentError" role="alert">{{ contentError }}</p>
        <button v-if="contentError" type="button" class="button" @click="loadContent">重試</button>
        <p v-else role="status">正在載入新聞內文…</p>
      </div>
      <div
        v-if="readerArticle.content && tab !== 'analysis'"
        :id="`reader-panel-${tab}`"
        class="reader-content"
        role="tabpanel"
        :aria-labelledby="`reader-tab-${tab}`"
        tabindex="0"
      >
        <template v-if="tab === 'summary'"
          ><div class="section-label">
            <AppIcon name="spark" :size="17" />值得關注的重點
          </div>
          <p v-if="analysis?.summary" class="reader-paragraph">{{ analysis.summary }}</p>
          <ol v-else-if="article.summary.length" class="summary-list">
            <li v-for="(sentence, index) in article.summary" :key="index">
              {{ sentence }}
            </li>
          </ol>
          <p v-if="!analysis?.summary" class="reader-footnote">
            {{ article.summary.length
              ? "目前顯示展示用重點句，可在 NLP 分析產生 AI 摘要。"
              : "在 NLP 分析分頁可產生這篇新聞的中文摘要。" }}
          </p></template
        >
        <template v-else-if="tab === 'content'"
          ><div v-if="article.contentType === 'excerpt'" class="excerpt-notice">
            這筆來源資料可能只有截斷摘要，完整內容請前往原文。
          </div>
          <p
            v-for="(paragraph, index) in readerArticle.content
              .split(/\n+/)
              .filter(Boolean)"
            :key="index"
            class="reader-paragraph"
          >
            {{ paragraph }}
          </p></template
        >
      </div>
      <div
        v-if="readerArticle.content"
        v-show="tab === 'analysis'"
        id="reader-panel-analysis"
        class="reader-content"
        role="tabpanel"
        aria-labelledby="reader-tab-analysis"
        tabindex="0"
      >
        <ArticleAnalysis :key="article.id" :article="readerArticle" @analyzed="analysis = $event" />
        <template v-if="article.companyIds?.length">
          <div class="analysis-row">
            <strong>相關公司（展示標籤）</strong>
            <div class="article-tags">
              <RouterLink
                v-for="id in article.companyIds"
                :key="id"
                :to="{ path: '/companies', query: { company: id } }"
                class="company-link"
                @click="dialog.close()"
                >{{ companyById(id)?.name }}</RouterLink>
            </div>
          </div>
        </template>
      </div>
    </template>
  </dialog>
</template>
