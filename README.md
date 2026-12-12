# FinSight 公司新聞研究助理

一個以公司近期新聞為依據的 AI 對話平台，提供新聞爬取、資料分析與走勢判讀，並回傳參考新聞原文、繁體中文翻譯、語音及關鍵詞文字雲。

<img src="./frontend/screenshot.png" width="600" />

## 核心功能

- 公司新聞對話與連續追問
- 以公司名稱、關鍵詞搜尋已保存新聞
- 資料不足或新聞較舊時，更新 CNBC 科技新聞
- 新爬取新聞先經 Azure Language 分析，再保存至 SQLite
- AI 根據新聞原文與分析結果，產生結論、解讀及參考依據
- 回傳參考新聞原文、來源連結、日期與繁體中文翻譯
- 將 AI 回答與翻譯後的新聞正文轉成語音
- 彙整新聞實體與關鍵詞，產生文字雲圖片
- 提供 CNBC CSV 批次清洗工具（獨立執行，不屬於即時對話流程）

## 技術架構

### Frontend

- Vue 3
- Vite
- Node.js 啟動腳本

### Backend

- Python 3.11+
- FastAPI、Uvicorn
- SQLite
- Python urllib 與 BeautifulSoup

### AI 與分析服務

- Azure Language：語言、情緒、實體與關鍵詞分析
- Azure OpenAI：搜尋規劃及新聞整合回答
- Azure Translator：繁體中文翻譯
- Azure Speech：臺灣華語語音
- Python wordcloud：文字雲圖片

## 安裝與執行

### 1. 環境需求

- Node.js 20.19+ 或 22.12+
- npm
- Python 3.11+
- Azure Language、Azure OpenAI、Azure Translator、Azure Speech 資源

### 2. 設定後端

在專案根目錄使用 PowerShell 執行：

```powershell
py -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
```

在 `backend/.env` 填入 Azure 資源設定：

```dotenv
AZURE_LANGUAGE_ENDPOINT=
AZURE_LANGUAGE_KEY=
AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_CHAT_DEPLOYMENT_NAME=
AZURE_TRANSLATOR_KEY=
AZURE_TRANSLATOR_REGION=
AZURE_SPEECH_KEY=
AZURE_SPEECH_REGION=
```

### 3. 安裝前端套件

```powershell
cd frontend
npm ci
```

### 4. 啟動前後端

在 `frontend/` 目錄執行：

```powershell
npm run start
```

啟動腳本會先檢查後端；若後端尚未運作，會啟動 FastAPI，健康檢查通過後再啟動 Vite。若後端已正常運作，會直接重用。按 `Ctrl+C` 可停止這次啟動的服務。

- 網站：<http://127.0.0.1:5173/>
- 後端健康檢查：<http://127.0.0.1:8000/api/health>
- API 文件：<http://127.0.0.1:8000/docs>

## 專案限制

- 目前新聞爬蟲以 CNBC 科技新聞為主。
- 專案未連接股價行情 API；AI 提供的是新聞內容判讀，不是股價預測。
- 前端不保存新聞資料；新聞與分析結果由後端搜尋並回傳。
