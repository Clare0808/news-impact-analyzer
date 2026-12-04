# FinSight 後端

FastAPI 負責公司新聞對話、新聞擷取、Azure Language 分析和 SQLite 保存。爬蟲回傳的每篇新新聞先經 Azure Language 的語言偵測、情緒分析、實體辨識與關鍵詞擷取；分析成功後才寫入資料庫。

## 本機啟動

在專案根目錄執行，使用 Python 3.11 或更新版本：

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

在 `backend/.env` 填入 Azure 資源設定後啟動：

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

互動式 API 文件位於 `http://127.0.0.1:8000/docs`。

| 功能 | 必要設定 |
| --- | --- |
| Azure Language 新聞分析 | `AZURE_LANGUAGE_ENDPOINT`、`AZURE_LANGUAGE_KEY` |
| Azure OpenAI 對話與檢索規劃 | `AZURE_OPENAI_ENDPOINT`、`AZURE_OPENAI_API_KEY`、`AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`（支援結構化輸出的部署） |
| Azure Translator 英文翻譯 | `AZURE_TRANSLATOR_KEY`、區域資源需要 `AZURE_TRANSLATOR_REGION` |
| Azure Speech 臺灣華語語音 | `AZURE_SPEECH_KEY`、`AZURE_SPEECH_REGION` |
| 繁中字型文字雲 | 選填 `WORD_CLOUD_FONT`；未指定時會嘗試系統字型 |

API Key 只由後端讀取。沒有 Azure Language 設定時不能分析或保存新爬取新聞；沒有 Azure OpenAI 設定時不能完成對話。

## 對話 API

`POST /api/chat` 接收公司、問題與選填的對話脈絡：

```json
{
  "company": "NVIDIA",
  "question": "近期新聞呈現什麼走勢？",
  "history": []
}
```

回應包含 AI 判斷摘要、走勢解讀、依據新聞原文與繁體中文翻譯、翻譯文字的 MP3 data URL、關鍵詞文字雲 PNG data URL，以及更新新聞狀態。語音單篇最多朗讀 2,000 字；翻譯內容較長時會標示截斷狀態。翻譯或語音服務未設定時會在 `warnings` 回報。

AI 先參考已保存資料決定檢索詞和資料是否足夠。資料不足或找不到該公司的新聞時，後端會呼叫 CNBC 科技新聞爬蟲，將最多八篇新文章逐篇送 Azure Language 分析，再保存到 SQLite。分析失敗的文章不會寫入資料庫，也不會用於回答。資料庫位於 `backend/data/finsight.sqlite3`，由後端建立。

目前 CNBC 爬蟲限定科技新聞；只有在該來源找到相關報導時才能提供依據。專案未連接股價行情服務，因此回答是新聞內容的整理與方向判讀，不是即時股價資料。

也可在後端啟動後手動要求更新，該指令會呼叫後端 API，新聞仍須通過 Azure Language 才會保存：

```powershell
python backend/crawlers/CNBC_crawler.py --limit 8
```

## 其他 API

| 方法及路徑 | 用途 |
| --- | --- |
| `GET /api/health` | 健康檢查 |
| `POST /api/news/refresh` | 擷取 CNBC 最新新聞，先經 Azure Language 分析再保存 |
| `POST /api/analyze` | 單篇新聞翻譯、情緒、實體、關鍵詞與市場觀察 |
| `POST /api/word-cloud` | 以關鍵詞頻率產生 PNG |
| `POST /api/speech` | 以臺灣華語產生 MP3 |
