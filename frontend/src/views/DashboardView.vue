<script setup>
import { computed, onMounted } from "vue";
import NewsCard from "../components/NewsCard.vue";
import SentimentChart from "../components/SentimentChart.vue";
import { notify, useWorkspace } from "../composables/useWorkspace.js";
import {
  companies,
  exportNews,
  shortDate,
  sources,
} from "../services/newsService.js";
import AppIcon from "../components/AppIcon.vue";

const { articles, catalog, loadCnbcNews, openArticle } = useWorkspace();
const latest = computed(() => [...catalog.value]
  .sort((a, b) => b.publishedAt.localeCompare(a.publishedAt)).slice(0, 4));
const lead = computed(() => latest.value[0]);
onMounted(loadCnbcNews);
const firstDate = articles.at(-1)?.publishedAt;
const lastDate = articles[0]?.publishedAt;
const keywordCounts = computed(() => {
  const counts = new Map();
  articles.forEach((article) =>
    article.keywords.forEach((word) =>
      counts.set(word, (counts.get(word) || 0) + 1)
    )
  );
  return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
});
const companyCounts = companies.map((company) => ({
  ...company,
  count: articles.filter((article) => article.companyIds.includes(company.id))
    .length,
}));
function download() {
  exportNews(articles);
  notify(`已匯出 ${articles.length} 篇展示新聞`);
}
</script>

<template>
  <header class="page-heading overview-heading">
    <h1>財經新聞總覽</h1>
    <RouterLink to="/news" class="text-link">探索全部新聞<AppIcon name="chevron" :size="15" /></RouterLink>
  </header>
  <section v-if="lead" class="front-page" aria-label="近期收錄新聞">
    <article class="lead-story">
      <div class="lead-meta">
        <strong>{{ lead.source }}</strong>
        <time :datetime="lead.publishedAt">{{ shortDate(lead.publishedAt, true) }}</time>
        <span>{{ lead.category }}</span>
      </div>
      <h2 :lang="lead.sourceLanguage">{{ lead.title }}</h2>
      <p class="article-excerpt">{{ lead.excerpt }}</p>
      <div class="lead-actions">
        <button class="button primary" type="button" @click="openArticle(lead)">閱讀新聞<AppIcon name="chevron" :size="16" /></button>
        <button class="button" type="button" @click="openArticle(lead, 'analysis')">NLP 分析</button>
      </div>
    </article>
    <div class="panel latest-panel">
      <div class="panel-heading"><h2>更多近期報導</h2></div>
      <NewsCard v-for="article in latest.slice(1)" :key="article.id" :article="article" compact />
    </div>
  </section>

  <section class="overview-section" aria-labelledby="sample-heading">
    <div class="section-heading">
      <div>
        <h2 id="sample-heading">臺灣新聞樣本</h2>
        <p class="section-caption">{{ articles.length }} 篇新聞 · {{ sources.length }} 家媒體<span v-if="firstDate && lastDate"> · {{ shortDate(firstDate) }}–{{ shortDate(lastDate) }}</span></p>
      </div>
      <button class="text-link" type="button" @click="download"><AppIcon name="download" :size="16" />匯出樣本</button>
    </div>
    <div class="overview-analysis">
      <section class="panel">
        <div class="panel-heading">
          <h2>新聞情緒分布</h2>
          <span class="panel-subtitle">依展示標籤統計</span>
        </div>
        <SentimentChart :articles="articles" />
      </section>
      <section class="panel topics-panel">
        <div class="panel-heading">
          <h2>熱門關鍵詞</h2>
          <RouterLink to="/insights" class="text-link">查看統計</RouterLink>
        </div>
        <RouterLink
          v-for="[word, count] in keywordCounts"
          :key="word"
          :to="{ path: '/news', query: { q: word } }"
          class="topic-row"
        >
          <strong>{{ word }}</strong>
          <span class="topic-meter" aria-hidden="true">
            <i :style="{ width: `${(count / keywordCounts[0][1]) * 100}%` }"></i>
          </span>
          <span class="topic-count">{{ count }} 篇</span>
        </RouterLink>
      </section>
    </div>
  </section>

  <section class="overview-section" aria-labelledby="company-title">
    <div class="section-heading">
      <h2 id="company-title">公司觀測</h2>
      <RouterLink to="/companies" class="text-link">查看全部</RouterLink>
    </div>
    <div class="company-strip">
      <RouterLink
        v-for="company in companyCounts"
        :key="company.id"
        :to="{ path: '/companies', query: { company: company.id } }"
        class="company-mini"
      >
        <span
          class="company-avatar"
          :class="company.color"
          aria-hidden="true"
          >{{ company.initials }}</span
        >
        <span>
          <strong>{{ company.name }}</strong>
          <small>{{ company.code }} · {{ company.count }} 篇</small>
        </span>
      </RouterLink>
    </div>
  </section>
</template>
