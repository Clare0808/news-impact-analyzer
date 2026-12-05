<script setup>
  const emit = defineEmits(['open-analysis']);
</script>

<template>
  <div class="landing-page">
    <aside
      class="sidebar"
      aria-label="主要導覽"
    >
      <a
        class="brand"
        href="#home"
        aria-label="FinSight 首頁"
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
          class="side-nav-link active"
          href="#home"
          title="首頁"
          aria-current="page"
        >
          <span
            class="nav-glyph"
            aria-hidden="true"
            ><i class="fa-solid fa-house"></i
          ></span>
          <span class="sr-only">首頁</span>
        </a>
        <a
          class="side-nav-link"
          href="#analysis"
          title="分析"
          @click.prevent="emit('open-analysis')"
        >
          <span
            class="nav-glyph"
            aria-hidden="true"
            ><i class="fa-solid fa-star"></i
          ></span>
          <span class="sr-only">分析</span>
        </a>
      </nav>
    </aside>

    <main
      id="home"
      class="landing-content"
    >
      <header class="landing-hero">
        <h1>嗨，歡迎使用 <span>FinSight</span></h1>
        <p class="landing-intro">透過近期新聞與 AI 整理，快速掌握企業動態、可能影響與判斷依據。</p>
        <button
          class="landing-action"
          type="button"
          @click="emit('open-analysis')"
        >
          開始分析
        </button>
      </header>

      <section
        class="landing-features"
        aria-labelledby="landing-features-title"
      >
        <div class="landing-section-heading">
          <h2 id="landing-features-title">FinSight 可以幫你什麼 ?</h2>
        </div>
        <div class="landing-feature-grid">
          <article class="landing-feature-card">
            <span class="landing-feature-icon">
              <i
                class="fa-solid fa-newspaper"
                aria-hidden="true"
              ></i>
            </span>
            <h3>近期新聞整合</h3>
            <p>搜尋並整理公司相關報導，資料不足時可更新最新新聞。</p>
          </article>

          <article class="landing-feature-card">
            <span class="landing-feature-icon">
              <i
                class="fa-solid fa-chart-line"
                aria-hidden="true"
              ></i>
            </span>
            <h3>AI 趨勢觀察</h3>
            <p>綜合新聞內容與語言分析，整理近期走勢線索和正負面因素。</p>
          </article>

          <article class="landing-feature-card">
            <span class="landing-feature-icon">
              <i
                class="fa-solid fa-headphones"
                aria-hidden="true"
              ></i>
            </span>
            <h3>完整判斷依據</h3>
            <p>查看新聞原文、中文翻譯、語音播放和關鍵字文字雲。</p>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
  .landing-page {
    display: grid;
    grid-template-columns: 100px minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr);
    width: 100%;
    height: 100%;
    min-height: 0;
    overflow: hidden;
    background: var(--paper);
  }

  .landing-content {
    display: grid;
    align-content: center;
    width: min(960px, calc(100% - 80px));
    min-width: 0;
    min-height: 0;
    gap: 54px;
    margin: 0 auto;
    padding: 38px 0;
    overflow-y: auto;
  }

  .landing-hero {
    max-width: 760px;
    animation: landing-rise 650ms cubic-bezier(0.22, 1, 0.36, 1) both;
  }

  .landing-eyebrow,
  .landing-section-heading > p,
  .landing-feature-index {
    margin: 0;
    color: #a65b3d;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0.12em;
  }

  .landing-hero h1 {
    margin: 12px 0 10px;
    color: #17364e;
    font-size: clamp(34px, 4.5vw, 56px);
    font-weight: 600;
    letter-spacing: -0.04em;
    line-height: 1.25;
  }

  .landing-hero h1 span {
    color: #a9583d;
  }

  .landing-intro {
    max-width: 620px;
    margin: 0;
    color: #68757b;
    font-size: 18px;
    line-height: 1.8;
  }

  .landing-action {
    display: inline-flex;
    align-items: center;
    gap: 12px;
    margin-top: 24px;
    padding: 13px 18px;
    border: 0;
    border-radius: 6px;
    background: var(--navy);
    color: #fff8e9;
    font-size: 16px;
    font-weight: 700;
    transition:
      background 0.18s ease,
      transform 0.18s ease;
  }

  .landing-action:hover {
    transform: translateY(-1px);
    background: #a9583d;
  }

  .landing-features {
    width: 100%;
  }

  .landing-section-heading h2 {
    margin: 7px 0 0;
    margin-top: 20px;
    color: #17364e;
    font-size: 24px;
    font-weight: 600;
  }

  .landing-section-heading {
    animation: landing-rise 650ms 100ms cubic-bezier(0.22, 1, 0.36, 1) both;
  }

  .landing-feature-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin-top: 18px;
  }

  .landing-feature-card {
    min-width: 0;
    padding: 18px;
    border: 1px solid #e1d3bd;
    border-radius: 9px;
    background: var(--paper-card);
    box-shadow: 0 5px 15px #57442b0c;
    animation: landing-rise 650ms cubic-bezier(0.22, 1, 0.36, 1) both;
    transition:
      translate 180ms ease,
      box-shadow 180ms ease,
      border-color 180ms ease;
  }

  .landing-feature-card:nth-child(1) {
    animation-delay: 180ms;
  }

  .landing-feature-card:nth-child(2) {
    animation-delay: 300ms;
  }

  .landing-feature-card:nth-child(3) {
    animation-delay: 420ms;
  }

  .landing-feature-card:hover {
    translate: 0 -4px;
    border-color: #c6a789;
    box-shadow: 0 12px 24px #57442b18;
  }

  .landing-feature-icon {
    display: grid;
    width: 38px;
    height: 38px;
    place-items: center;
    border-radius: 50%;
    background: #efe2ce;
    color: #a9583d;
    font-size: 17px;
    margin-bottom: 20px;
    transition:
      background 180ms ease,
      color 180ms ease,
      scale 180ms ease,
      rotate 180ms ease;
  }

  .landing-feature-card:hover .landing-feature-icon {
    rotate: -6deg;
    scale: 1.08;
    background: #a9583d;
    color: #fff8e9;
  }

  .landing-feature-index {
    margin-top: 15px;
    color: #9c9384;
    font-size: 16px;
    letter-spacing: 0.08em;
  }

  .landing-feature-card h3 {
    margin: 6px 0;
    margin-bottom: 20px;
    color: #17364e;
    font-size: 22px;
  }

  .landing-feature-card > p:last-child {
    margin: 0;
    color: #68757b;
    font-size: 16px;
    line-height: 1.7;
  }

  @keyframes landing-rise {
    from {
      opacity: 0;
      transform: translateY(18px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .landing-hero,
    .landing-section-heading,
    .landing-feature-card {
      animation: none;
    }

    .landing-feature-card,
    .landing-feature-icon {
      transition: none;
    }

    .landing-feature-card:hover {
      translate: none;
    }
  }

  @media (max-width: 1120px) {
    .landing-page {
      grid-template-columns: 84px minmax(0, 1fr);
    }
  }

  @media (max-width: 900px) {
    .landing-page {
      grid-template-columns: 66px minmax(0, 1fr);
    }

    .landing-page :deep(.sidebar) {
      grid-row: 1;
    }

    .landing-content {
      width: min(760px, calc(100% - 44px));
      gap: 36px;
    }

    .landing-feature-grid {
      grid-template-columns: 1fr;
    }
  }

  @media (max-width: 600px) {
    .landing-page {
      grid-template-columns: minmax(0, 1fr);
      grid-template-rows: 58px minmax(0, 1fr);
    }

    .landing-content {
      grid-column: 1;
      grid-row: 2;
      width: calc(100% - 32px);
      gap: 30px;
      padding: 28px 0;
    }

    .landing-hero h1 {
      font-size: 36px;
    }

    .landing-intro {
      font-size: 16px;
    }

    .landing-section-heading h2 {
      font-size: 21px;
    }

    .landing-feature-card {
      padding: 15px;
    }
  }
</style>
