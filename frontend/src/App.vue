<script setup>
  import { computed, nextTick, ref, watch } from 'vue';
  import { askFinSight } from './services/chatService.js';

  const company = ref('');
  const question = ref('');
  const turns = ref([]);
  const loading = ref(false);
  const error = ref('');
  const chatBody = ref(null);
  const questionInput = ref(null);

  const hasConversation = computed(() => turns.value.length > 0);
  const latestResult = computed(() => {
    for (let index = turns.value.length - 1; index >= 0; index -= 1) {
      if (turns.value[index].result) return turns.value[index].result;
    }
    return null;
  });

  const examples = [
    { company: 'NVIDIA', question: '近期有哪些消息影響 NVIDIA？目前新聞呈現什麼走勢？' },
    { company: 'TSMC', question: '台積電近期的產業消息與可能影響是什麼？' },
    { company: 'Microsoft', question: '近期新聞對 Microsoft 的 AI 投資和展望怎麼說？' },
  ];

  function newConversation() {
    turns.value = [];
    error.value = '';
    question.value = '';
    nextTick(() => questionInput.value?.focus());
  }

  function formatDate(value) {
    if (!value) return '日期不明';
    return new Intl.DateTimeFormat('zh-TW', {
      timeZone: 'Asia/Taipei',
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
    }).format(new Date(value));
  }

  function sentimentLabel(value) {
    return (
      { positive: '偏正向', neutral: '中性', negative: '偏負向', mixed: '多空交錯' }[value] ||
      '資料不足'
    );
  }

  function decisionLabel(result) {
    if (!result?.evidence?.length || /資料不足|無法判斷|無法確認/.test(result.conclusion || '')) {
      return '無法判斷';
    }
    return sentimentLabel(result.sentiment);
  }

  async function sendMessage() {
    const selectedCompany = company.value.trim();
    const prompt = question.value.trim();
    if (!selectedCompany || !prompt || loading.value) return;

    error.value = '';
    question.value = '';
    const turn = {
      id: crypto.randomUUID?.() || String(Date.now()),
      company: selectedCompany,
      question: prompt,
      result: null,
      error: '',
    };
    turns.value.push(turn);
    loading.value = true;
    await scrollToBottom();

    const history = turns.value
      .slice(0, -1)
      .filter((item) => item.result)
      .slice(-8)
      .map((item) => ({
        question: item.question,
        answer: `${item.result.conclusion}\n${item.result.answer}`.slice(0, 5000),
      }));

    try {
      const result = await askFinSight({
        company: selectedCompany,
        question: prompt,
        history,
      });
      const turnIndex = turns.value.findIndex((item) => item.id === turn.id);
      if (turnIndex !== -1) turns.value[turnIndex].result = result;
    } catch (requestError) {
      const turnIndex = turns.value.findIndex((item) => item.id === turn.id);
      if (turnIndex !== -1) {
        turns.value[turnIndex].error = requestError.message || '目前無法完成分析，請稍後再試。';
        error.value = turns.value[turnIndex].error;
      }
    } finally {
      loading.value = false;
      await scrollToBottom();
    }
  }

  function useExample(item) {
    company.value = item.company;
    question.value = item.question;
    nextTick(() => questionInput.value?.focus());
  }

  function onComposerKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  async function scrollToBottom() {
    await nextTick();
    if (chatBody.value) chatBody.value.scrollTop = chatBody.value.scrollHeight;
  }

  watch(() => turns.value.length, scrollToBottom);
</script>

<template>
  <div class="workspace">
    <aside
      class="sidebar"
      aria-label="主要導覽"
    >
      <a
        class="brand"
        href="#top"
        aria-label="FinSight 公司研究首頁"
      >
        <span
          class="brand-mark"
          aria-hidden="true"
          >F</span
        >
        <span class="brand-name">FinSight</span>
      </a>

      <button
        class="new-chat-button"
        type="button"
        @click="newConversation"
      >
        <span
          class="nav-glyph"
          aria-hidden="true"
          >＋</span
        ><span>開始新對話</span>
      </button>

      <span class="sidebar-label">工作區</span>
      <nav class="side-nav">
        <a
          class="side-nav-link active"
          href="#conversation"
          aria-current="page"
          ><span
            class="nav-glyph"
            aria-hidden="true"
            >⌂</span
          ><span>公司研究</span></a
        >
        <a
          class="side-nav-link"
          href="#analysis-output"
          ><span
            class="nav-glyph"
            aria-hidden="true"
            >◈</span
          ><span>分析輸出</span></a
        >
      </nav>
    </aside>

    <main
      id="top"
      class="main-panel"
    >
      <section
        id="conversation"
        ref="chatBody"
        class="chat-scroll"
        aria-label="對話內容"
      >
        <div
          v-if="!hasConversation"
          class="welcome-wrap"
        >
          <div class="welcome-orbit"><span>F</span><i></i><b></b></div>
          <h1>看懂新聞，<em>掌握脈絡。</em></h1>
          <p class="welcome-copy">
            輸入公司名稱與問題，整理近期報導的方向與依據。完整原文、翻譯和媒體輸出會顯示在右側。
          </p>

          <div class="example-grid">
            <button
              v-for="item in examples"
              :key="item.company"
              class="example-card"
              type="button"
              @click="useExample(item)"
            >
              <span class="example-company">{{ item.company }}</span>
              <span class="example-question">{{ item.question }}</span>
            </button>
          </div>
        </div>

        <div
          v-else
          class="conversation"
        >
          <article
            v-for="turn in turns"
            :key="turn.id"
            class="turn"
          >
            <div class="user-message-row">
              <div class="user-message">
                <span class="company-chip">{{ turn.company }}</span>
                <p>{{ turn.question }}</p>
              </div>
              <span
                class="user-avatar"
                aria-hidden="true"
                >你</span
              >
            </div>

            <div
              v-if="turn.result"
              class="assistant-row"
            >
              <div
                class="assistant-avatar"
                aria-hidden="true"
              >
                F
              </div>
              <div class="assistant-content">
                <div class="assistant-name">FinSight <span>新聞研究助理</span></div>
                <section class="conclusion-card">
                  <div class="conclusion-topline">
                    <span class="conclusion-label">判斷摘要</span
                    ><span
                      class="sentiment-pill"
                      :class="`sentiment-${turn.result.sentiment}`"
                      >{{ sentimentLabel(turn.result.sentiment) }}</span
                    >
                  </div>
                  <h2>{{ turn.result.conclusion }}</h2>
                  <p>{{ turn.result.answer }}</p>
                  <div class="result-meta">
                    <span>截至 {{ formatDate(turn.result.asOf) }}</span>
                    <span
                      v-if="turn.result.crawled && turn.result.crawledArticleCount"
                      class="updated-label"
                      >已更新新聞 · 新增分析 {{ turn.result.crawledArticleCount }} 篇</span
                    >
                    <span
                      v-else-if="turn.result.crawled"
                      class="updated-label"
                      >已檢查最新新聞</span
                    >
                    <span v-else>依已保存新聞分析</span>
                  </div>
                </section>
                <p
                  v-if="turn.result.crawlNote"
                  class="crawl-note"
                >
                  <span>↻</span> {{ turn.result.crawlNote }}
                </p>
                <p
                  v-if="turn.result.evidence?.length"
                  class="evidence-hint"
                >
                  已整理 {{ turn.result.evidence.length }} 篇參考新聞，原文與語音輸出請見右側。
                </p>
                <div
                  v-if="turn.result.warnings?.length"
                  class="warning-list"
                  role="status"
                >
                  <p
                    v-for="warning in turn.result.warnings"
                    :key="warning"
                  >
                    {{ warning }}
                  </p>
                </div>
              </div>
            </div>
            <div
              v-else-if="turn.error"
              class="assistant-row"
            >
              <div
                class="assistant-avatar"
                aria-hidden="true"
              >
                F
              </div>
              <div class="request-error">
                <strong>這次沒有完成分析</strong>
                <p>{{ turn.error }}</p>
              </div>
            </div>
            <div
              v-else-if="loading && turn === turns[turns.length - 1]"
              class="assistant-row loading-row"
            >
              <div
                class="assistant-avatar"
                aria-hidden="true"
              >
                F
              </div>
              <div class="thinking">
                <span class="thinking-dots"><i></i><i></i><i></i></span
                ><span>正在檢索新聞並整理依據…</span>
              </div>
            </div>
          </article>
        </div>
      </section>

      <footer class="composer-area">
        <form
          class="composer"
          @submit.prevent="sendMessage"
        >
          <label class="question-input-wrap"
            ><span class="sr-only">輸入問題</span
            ><textarea
              ref="questionInput"
              v-model="question"
              rows="1"
              maxlength="2000"
              placeholder="詢問公司的近期走勢、新聞或產業動態…"
              :disabled="loading"
              @keydown="onComposerKeydown"
            ></textarea>
          </label>
          <button
            class="send-button"
            type="submit"
            :disabled="loading || !company.trim() || !question.trim()"
            aria-label="送出問題"
          >
            <span
              v-if="loading"
              class="button-spinner"
            ></span
            ><span
              v-else
              aria-hidden="true"
              ><i class="fa-regular fa-paper-plane"></i
            ></span>
          </button>
        </form>
        <p
          v-if="error && !hasConversation"
          class="global-error"
          role="alert"
        >
          {{ error }}
        </p>
      </footer>
    </main>

    <aside
      id="analysis-output"
      class="results-panel"
      aria-label="分析輸出"
    >
      <div
        v-if="latestResult"
        class="results-scroll"
      >
        <section class="output-section wordcloud-output">
          <div class="output-section-heading">
            <span class="output-index">01</span>
            <div>
              <span class="output-kicker">KEYWORDS</span>
              <h3>新聞文字雲</h3>
            </div>
          </div>
          <div
            v-if="latestResult.wordCloud"
            class="wordcloud-frame"
          >
            <img
              :src="latestResult.wordCloud"
              alt="依新聞關鍵詞頻率產生的文字雲"
            />
          </div>
          <div
            v-else
            class="output-empty"
          >
            目前沒有足夠的關鍵詞可產生文字雲。
          </div>
        </section>

        <section class="output-section audio-output">
          <div class="output-section-heading">
            <span class="output-index">02</span>
            <div>
              <span class="output-kicker">AUDIO</span>
              <h3>繁中語音</h3>
            </div>
          </div>
          <div
            v-if="latestResult.evidence?.some((article) => article.speech?.audioDataUrl)"
            class="audio-list"
          >
            <div
              v-for="article in latestResult.evidence"
              :key="`audio-${article.id}`"
              class="audio-item"
            >
              <div class="audio-item-title">
                <span
                  class="audio-wave"
                  aria-hidden="true"
                  >♫</span
                ><span>{{ article.translation?.title || article.title }}</span>
              </div>
              <audio
                v-if="article.speech?.audioDataUrl"
                class="audio-player"
                controls
                :src="article.speech.audioDataUrl"
              >
                瀏覽器不支援音訊播放
              </audio>
              <span
                v-if="article.speech?.truncated"
                class="audio-note"
                >朗讀翻譯前 {{ article.speech.text.length.toLocaleString() }} 字</span
              >
            </div>
          </div>
          <div
            v-else
            class="output-empty"
          >
            這次沒有可播放的翻譯語音。
          </div>
        </section>

        <section class="output-section decision-output">
          <div class="output-section-heading">
            <span class="output-index">03</span>
            <div>
              <span class="output-kicker">ASSESSMENT</span>
              <h3>判斷結果</h3>
            </div>
            <span
              class="sentiment-pill"
              :class="`sentiment-${latestResult.sentiment}`"
              >{{ decisionLabel(latestResult) }}</span
            >
          </div>
          <div class="decision-card">
            <h4>{{ latestResult.conclusion || decisionLabel(latestResult) }}</h4>
          </div>
        </section>

        <section class="output-section references-output">
          <div class="output-section-heading">
            <span class="output-index">04</span>
            <div>
              <span class="output-kicker">SOURCE ARTICLES</span>
              <h3>判斷參考新聞</h3>
            </div>
            <span class="reference-count">{{ latestResult.evidence?.length || 0 }} 篇</span>
          </div>
          <div
            v-if="latestResult.evidence?.length"
            class="reference-list"
          >
            <article
              v-for="article in latestResult.evidence"
              :key="article.id"
              class="reference-card"
            >
              <div class="reference-meta">
                <span class="source-mark">{{ article.source === 'CNBC' ? 'C' : 'N' }}</span><span>{{
                  article.source
                }}</span
                ><i>·</i><time>{{ formatDate(article.publishedAt) }}</time>
              </div>
              <h4>{{ article.title }}</h4>
              <a
                class="source-link"
                :href="article.url"
                target="_blank"
                rel="noopener noreferrer"
                >閱讀來源網站 <span aria-hidden="true">↗</span></a
              >
              <div class="original-block">
                <div class="article-text-label">新聞原文</div>
                <p>{{ article.original }}</p>
              </div>
              <details
                class="translation-details"
                open
              >
                <summary>查看繁體中文翻譯 <span aria-hidden="true">⌄</span></summary>
                <div
                  v-if="article.translation"
                  class="translation-copy"
                >
                  <strong>{{ article.translation.title }}</strong>
                  <p>{{ article.translation.text }}</p>
                  <span
                    v-if="article.translationTruncated"
                    class="audio-note"
                    >僅翻譯分析範圍</span
                  >
                </div>
                <p
                  v-else
                  class="missing-translation"
                >
                  目前無法取得翻譯。
                </p>
              </details>
            </article>
          </div>
          <div
            v-else
            class="output-empty"
          >
            目前沒有找到可作為判斷依據的新聞。
          </div>
          <div
            v-if="latestResult.warnings?.length"
            class="warning-list output-warnings"
            role="status"
          >
            <p
              v-for="warning in latestResult.warnings"
              :key="warning"
            >
              {{ warning }}
            </p>
          </div>
        </section>
      </div>

      <div
        v-else
        class="results-placeholder"
        aria-label="分析輸出預覽"
      >
        <div class="placeholder-card placeholder-wordcloud">
          <div class="placeholder-heading">
            <span>01</span>
            <div>
              <strong>新聞文字雲</strong>
              <p>關鍵字視覺化</p>
            </div>
          </div>
          <div
            class="placeholder-visual wordcloud-visual"
            aria-hidden="true"
          >
            <i></i><i></i><i></i><i></i><i></i>
          </div>
        </div>
        <div class="placeholder-card placeholder-audio">
          <div class="placeholder-heading">
            <span>02</span>
            <div>
              <strong>繁中語音</strong>
              <p>播放翻譯內容</p>
            </div>
          </div>
          <div
            class="placeholder-visual audio-visual"
            aria-hidden="true"
          >
            <i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i>
          </div>
        </div>
        <div class="placeholder-card placeholder-decision">
          <div class="placeholder-heading">
            <span>03</span>
            <div>
              <strong>判斷結果</strong>
              <p>正向、負向或無法判斷</p>
            </div>
          </div>
          <div
            class="placeholder-visual text-visual"
            aria-hidden="true"
          >
            <i></i><i></i><i></i>
          </div>
        </div>
        <div class="placeholder-card placeholder-references">
          <div class="placeholder-heading">
            <span>04</span>
            <div>
              <strong>判斷參考新聞</strong>
              <p>原文、繁中翻譯與來源</p>
            </div>
          </div>
          <div
            class="placeholder-visual article-visual"
            aria-hidden="true"
          >
            <i></i><i></i><i></i>
          </div>
        </div>
      </div>
    </aside>
  </div>
</template>
