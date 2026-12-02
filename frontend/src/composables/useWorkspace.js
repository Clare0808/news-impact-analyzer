import { computed, ref } from "vue";
import { getCnbcNews, getNews } from "../services/newsService.js";

function readSaved() {
  try {
    const value = JSON.parse(localStorage.getItem("finsight:saved") || "[]");
    return Array.isArray(value)
      ? value.filter((id) => typeof id === "string")
      : [];
  } catch {
    return [];
  }
}

const articles = getNews();
const cnbcArticles = ref([]);
const catalog = computed(() => [...articles, ...cnbcArticles.value]);
const cnbcStatus = ref("idle");
const savedIds = ref(readSaved());
const selectedArticle = ref(null);
const readerTab = ref("reading");
const toast = ref("");
let toastTimer;

export function notify(message) {
  toast.value = message;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.value = "";
  }, 3500);
}

export function useWorkspace() {
  function toggleSaved(id) {
    const next = savedIds.value.includes(id)
      ? savedIds.value.filter((value) => value !== id)
      : [...savedIds.value, id];
    savedIds.value = next;
    try {
      localStorage.setItem("finsight:saved", JSON.stringify(next));
      notify(next.includes(id) ? "已加入我的收藏" : "已從收藏移除");
    } catch {
      notify("收藏已更新；瀏覽器目前無法儲存，重新整理後不會保留。");
    }
  }
  return {
    articles,
    catalog,
    cnbcStatus,
    async loadCnbcNews() {
      if (cnbcStatus.value === "loading" || cnbcStatus.value === "loaded") return;
      cnbcStatus.value = "loading";
      try {
        cnbcArticles.value = await getCnbcNews();
        cnbcStatus.value = "loaded";
      } catch {
        cnbcStatus.value = "error";
      }
    },
    savedIds,
    selectedArticle,
    readerTab,
    toast,
    savedArticles: computed(() =>
      catalog.value.filter((article) => savedIds.value.includes(article.id))
    ),
    isSaved: (id) => savedIds.value.includes(id),
    toggleSaved,
    openArticle: (article, tab = "reading") => {
      readerTab.value = tab;
      selectedArticle.value = article;
    },
    closeArticle: () => {
      selectedArticle.value = null;
    },
  };
}
