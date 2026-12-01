# FinSight 新聞分析後端

## 本機啟動

在專案根目錄執行以下指令。使用 Python 3.11 或更新版本。

```powershell
python -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
.\backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

請先在 `backend/.env` 填入既有 Azure 資源設定，再啟動服務。Git 已忽略 `.env`。API Key 只由後端讀取。

| 功能 | 環境變數 |
| --- | --- |
| Azure Language | `AZURE_LANGUAGE_ENDPOINT`、`AZURE_LANGUAGE_KEY` |
| Azure Translator | `AZURE_TRANSLATOR_KEY`、`AZURE_TRANSLATOR_REGION`（區域資源需要） |
| Azure OpenAI | `AZURE_OPENAI_ENDPOINT`、`AZURE_OPENAI_API_KEY`、`AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`（支援結構化輸出的 Chat Completions 部署） |
| Azure Speech | `AZURE_SPEECH_KEY`、`AZURE_SPEECH_REGION` |
| 中文文字雲 | `WORD_CLOUD_FONT` 可指定繁中文字型。預設嘗試 Windows 微軟正黑體或 Linux 的 Noto Sans CJK。 |

開啟 `http://127.0.0.1:8000/docs` 可以送出英文新聞測試。前端執行 `npm run dev` 後，也可在 **新聞探索** 選擇 CNBC，打開英文文章的 **NLP 分析** 分頁測試。正式架站時，請讓網站同一個網域的 `/api` 路徑轉送到後端。Linux 主機可安裝 `fonts-noto-cjk` 或提供繁中字型檔。

## API

| 方法及路徑 | 用途 |
| --- | --- |
| `GET /api/health` | 服務健康檢查 |
| `GET /api/news` | 爬蟲資料的分頁列表，支援 `q`、`source`、`offset`、`limit` |
| `GET /api/news/{article_id}` | 取得完整內文、來源網址、臺北時區發布時間與是否截斷 |
| `POST /api/analyze` | 接收 `text`、選填 `title`、`source_language` 和 `content_type`。回傳翻譯、整體與逐句情緒、人事時地物、關鍵詞頻率、AI 摘要和市場觀察。 |
| `POST /api/word-cloud` | 將分析結果中的 `frequencies` 放進同名 JSON 欄位，產生 PNG。 |
| `POST /api/speech` | 接收 `text`，以臺灣華語產生 MP3，單次上限 2,000 字元。 |

在 `POST /api/analyze` 可用以下虛構新聞練習。`source_language` 預設為 `auto`，支援 `en`、`zh-Hans`、`zh-Hant`。若 Translator 或 Agent 無法使用，已完成的語言分析會連同 `warnings` 回傳。

```json
{
  "title": "Acme Semiconductor raises revenue forecast",
  "text": "Acme Semiconductor raised its annual revenue forecast after receiving new chip orders. Acme Semiconductor shares rose 3% in Taipei on Tuesday.",
  "source_language": "en"
}
```

## 課程對照

| 課程主題 | 專題應用 |
| --- | --- |
| 文字分析與 NLTK | Azure Language 擷取關鍵詞。英文用 NLTK 取詞幹並過濾停用詞，中文依原文計數，再用 WordCloud 繪圖。 |
| Azure Language 情緒分析與人事時地物擷取 | 回傳文章及逐句情緒、人名、事件、時間、地點、組織或產品。 |
| Translator 與 Speech | 將英文標題及內文翻成繁體中文，並用臺灣華語朗讀摘要。 |
| Microsoft Agent Framework | 使用 Azure OpenAI 整合 NLP 結果及原文。每項市場觀察都帶有可回查的原文句子，標明報導所述的變動或可能的影響，再提出可追蹤的指標。 |

課程來源：[115-1 NLP – NCU 自然語言處理](https://hospitable-top-f1b.notion.site/115-1-NLP-NCU-bc3419cb831a83ffb705016c703d5b5e)。

## 更新爬蟲資料

安裝 `backend/crawlers/requirements.txt` 後，可從專案根目錄執行各支爬蟲，例如 `python backend/crawlers/CNA_crawler.py`。執行會更新 `backend/result/` 中對應來源的 CSV。新聞 API 會在檔案更新後讀取新資料。

CNBC 小量測試可指定另外的輸出檔，保留專案的原始 CSV。

```powershell
python backend/crawlers/CNBC_crawler.py --pages 1 --limit 3 --output CNBC_smoke.csv
```
