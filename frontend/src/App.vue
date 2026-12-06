<script setup>
  import { computed, nextTick, ref, watch } from 'vue';
  import { askFinSight } from './services/chatService.js';
  import HomePage from './HomePage.vue';

  const activePage = ref('home');
  const company = ref('');
  const question = ref('');
  const turns = ref([]);
  const loading = ref(false);
  const error = ref('');
  const chatBody = ref(null);
  const questionInput = ref(null);
  const playingAudioId = ref('');
  const audioPlayers = new Map();

  const hasConversation = computed(() => turns.value.length > 0);
  const latestResult = computed(() => {
    for (let index = turns.value.length - 1; index >= 0; index -= 1) {
      if (turns.value[index].result) return turns.value[index].result;
    }
    return null;
  });
  const analysisEntityCategoryLabels = [
    { key: 'person', label: '人物' },
    { key: 'event', label: '事件' },
    { key: 'time', label: '時間' },
    { key: 'place', label: '地點' },
    { key: 'thing', label: '事物' },
  ];
  const analysisEntityGroups = computed(() => {
    const entities = latestResult.value?.analysisInputs?.entities || {};
    return analysisEntityCategoryLabels
      .map(({ key, label }) => ({ key, label, values: entities[key] || [] }))
      .filter((group) => group.values.length);
  });
  const hasAnalysisInputs = computed(
    () =>
      analysisEntityGroups.value.length > 0 ||
      Boolean(latestResult.value?.analysisInputs?.keywords?.length),
  );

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

  function decisionSummary(result) {
    if (!result?.evidence?.length || /資料不足|無法判斷|無法確認/.test(result.conclusion || '')) {
      return '無法判斷';
    }
    return (
      {
        positive: '正向走勢',
        negative: '負向走勢',
        neutral: '中性觀望',
        mixed: '多空交錯',
      }[result.sentiment] || '無法判斷'
    );
  }

  function setAudioPlayer(id, element) {
    if (element) audioPlayers.set(id, element);
    else audioPlayers.delete(id);
  }

  function answerAudioId(turn) {
    return `answer-${turn.id}`;
  }

  function handleAudioState(id, isPlaying) {
    if (isPlaying) playingAudioId.value = id;
    else if (playingAudioId.value === id) playingAudioId.value = '';
  }

  async function toggleAudio(id) {
    const player = audioPlayers.get(id);
    if (!player) return;

    if (player.paused) {
      if (playingAudioId.value && playingAudioId.value !== id) {
        audioPlayers.get(playingAudioId.value)?.pause();
      }
      try {
        await player.play();
      } catch {
        handleAudioState(id, false);
      }
    } else {
      player.pause();
    }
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
  <HomePage
    v-if="activePage === 'home'"
    @open-analysis="activePage = 'analysis'"
  />
  <div
    v-else
    class="workspace"
  >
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

      <nav class="side-nav">
        <a
          class="side-nav-link"
          href="#home"
          title="首頁"
          @click.prevent="activePage = 'home'"
          ><span
            class="nav-glyph"
            aria-hidden="true"
            ><i class="fa-solid fa-house"></i></span
          ><span class="sr-only">主頁</span></a
        >
        <a
          class="side-nav-link active"
          href="#analysis-output"
          title="分析"
          aria-current="page"
          @click.prevent="activePage = 'analysis'"
          ><span
            class="nav-glyph"
            aria-hidden="true"
            ><i class="fa-solid fa-star"></i></span
          ><span class="sr-only">趨勢研究</span></a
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
          <div class="assistant-row welcome-assistant-row">
            <span
              class="assistant-avatar"
              aria-hidden="true"
              >F</span
            >
            <div class="assistant-content">
              <div class="assistant-name">FinSight</div>
              <div
                class="welcome-message"
                role="note"
              >
                <p style="color: #17364e">嗨！歡迎使用 FinSight。</p>
                <br />
                <p>
                  我已連線至最新財經新聞資料庫，隨時準備為你解讀市場動態與企業走勢關聯。<br /><br />
                  你可以直接問我：<br />
                  『最近有哪些新聞正在影響 鴻海 的股價走勢？』<br />
                  『幫我分析 聯發科 近一週的新聞情緒與潛在風險。』<br /><br />
                  請告訴我你今天想關注哪一家公司？
                </p>
              </div>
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
                <p>{{ turn.question }}</p>
              </div>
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
                <div class="assistant-name">FinSight</div>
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
                    <div
                      v-if="turn.result.answerSpeech?.audioDataUrl"
                      class="assistant-speech-control"
                    >
                      <audio
                        :ref="(element) => setAudioPlayer(answerAudioId(turn), element)"
                        class="audio-player"
                        :src="turn.result.answerSpeech.audioDataUrl"
                        preload="none"
                        @play="handleAudioState(answerAudioId(turn), true)"
                        @pause="handleAudioState(answerAudioId(turn), false)"
                        @ended="handleAudioState(answerAudioId(turn), false)"
                      ></audio>
                      <button
                        class="audio-play-control assistant-answer-audio"
                        :class="{ playing: playingAudioId === answerAudioId(turn) }"
                        type="button"
                        :aria-label="`${playingAudioId === answerAudioId(turn) ? '暫停' : '播放'}AI 分析語音`"
                        :title="
                          turn.result.answerSpeech.truncated
                            ? 'AI 回覆語音（僅朗讀前 2,000 字）'
                            : '播放 AI 回覆語音'
                        "
                        :aria-pressed="playingAudioId === answerAudioId(turn)"
                        @click="toggleAudio(answerAudioId(turn))"
                      >
                        <i
                          :class="
                            playingAudioId === answerAudioId(turn)
                              ? 'fa-solid fa-pause'
                              : 'fa-solid fa-volume-high'
                          "
                          aria-hidden="true"
                        ></i>
                      </button>
                    </div>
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
                ><span>正在檢索新聞並整理依據</span>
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
      <div class="results-scroll">
        <section class="decision-output">
          <div
            v-if="latestResult"
            class="decision-output-content"
          >
            <span
              class="sentiment-pill"
              :class="`sentiment-${latestResult.sentiment}`"
              >{{ sentimentLabel(latestResult.sentiment) }}</span
            >
            <strong class="decision-summary">{{ decisionSummary(latestResult) }}</strong>
          </div>
          <div
            v-else
            class="decision-placeholder"
          >
            <span class="output-placeholder-label">判斷結果</span>
          </div>
        </section>

        <section
          v-if="hasAnalysisInputs"
          class="analysis-inputs-panel"
          aria-label="AI 分析新聞資訊彙整"
        >
          <h3>分析新聞彙整</h3>
          <div
            v-for="group in analysisEntityGroups"
            :key="group.key"
            class="analysis-input-row"
          >
            <span class="analysis-input-label">{{ group.label }}</span>
            <div class="analysis-chip-list">
              <span
                v-for="value in group.values"
                :key="`${group.key}-${value}`"
                class="analysis-chip"
                >{{ value }}</span
              >
            </div>
          </div>
        </section>

        <section class="analysis-results keyword-results">
          <div
            v-if="latestResult?.analysisInputs?.keywords?.length"
            class="result-content"
          >
            <div class="output-section-heading">
              <h3>關鍵詞</h3>
            </div>
            <div class="analysis-chip-list">
              <span
                v-for="keyword in latestResult.analysisInputs.keywords"
                :key="keyword"
                class="analysis-chip"
                >{{ keyword }}</span
              >
            </div>
          </div>
          <div
            v-else
            class="result-placeholder"
          >
            <span class="output-placeholder-label">分析新聞彙整</span>
          </div>
        </section>

        <section class="output-section wordcloud-output">
          <div class="wordcloud-frame">
            <div class="wordcloud-inner-frame">
              <img
                v-if="latestResult?.wordCloud"
                :src="latestResult.wordCloud"
                alt="依新聞關鍵詞頻率產生的文字雲"
              />
              <span
                v-else-if="!latestResult"
                class="output-placeholder-label"
                >新聞文字雲</span
              >
              <span
                v-else
                class="output-unavailable"
                >目前沒有足夠的關鍵詞可產生文字雲。</span
              >
            </div>
          </div>
        </section>

        <section class="analysis-results references-output">
          <div
            v-if="latestResult"
            class="result-content"
          >
            <div class="output-section-heading">
              <h3>判斷參考新聞</h3>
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
                  <span>{{ article.source }}</span><i>·</i
                  ><time>{{ formatDate(article.publishedAt) }}</time>
                </div>
                <h4>{{ article.title }}</h4>
                <div class="original-block">
                  <div class="original-heading">
                    <div class="article-text-label">新聞原文</div>
                    <a
                      class="source-link"
                      :href="article.url"
                      target="_blank"
                      rel="noopener noreferrer"
                      >閱讀來源網站</a
                    >
                  </div>
                  <p>{{ article.original }}</p>
                </div>
                <details class="translation-details">
                  <summary>中文翻譯 <i class="fa-solid fa-caret-down"></i></summary>
                  <div
                    v-if="article.translation"
                    class="translation-copy"
                  >
                    <div class="translation-title-row">
                      <strong>{{ article.translation.title }}</strong>
                      <div
                        v-if="article.speech?.audioDataUrl"
                        class="translation-audio"
                      >
                        <audio
                          :ref="(element) => setAudioPlayer(article.id, element)"
                          class="audio-player"
                          :src="article.speech.audioDataUrl"
                          preload="none"
                          @play="handleAudioState(article.id, true)"
                          @pause="handleAudioState(article.id, false)"
                          @ended="handleAudioState(article.id, false)"
                        ></audio>
                        <button
                          class="audio-play-control"
                          :class="{ playing: playingAudioId === article.id }"
                          type="button"
                          :aria-label="`${playingAudioId === article.id ? '暫停' : '播放'}語音：${article.translation.title}`"
                          :title="`${article.translation.title}${article.speech.truncated ? `（僅朗讀前 ${article.speech.text.length.toLocaleString()} 字）` : ''}`"
                          :aria-pressed="playingAudioId === article.id"
                          @click="toggleAudio(article.id)"
                        >
                          <i
                            :class="
                              playingAudioId === article.id
                                ? 'fa-solid fa-pause'
                                : 'fa-solid fa-volume-high'
                            "
                            aria-hidden="true"
                          ></i>
                        </button>
                      </div>
                    </div>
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
          </div>
          <div
            v-else
            class="result-placeholder"
          >
            <span class="output-placeholder-label">判斷參考新聞</span>
          </div>
        </section>
      </div>
    </aside>
  </div>
</template>
