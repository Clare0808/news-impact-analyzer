# FinSight 公司新聞研究助理

FinSight 是以公司近期新聞為依據的 AI 對話工具。使用者輸入公司名稱或代號與問題，後端檢索已經過 Azure Language 分析並保存的新聞；資料不足時，AI 可要求更新新聞。回答會附上判斷摘要、新聞原文與繁中翻譯、翻譯語音及新聞關鍵詞文字雲。

## 專案組成

- `frontend/`：Vue 對話介面，不含新聞樣本或靜態新聞資料。
- `backend/`：FastAPI、Azure Language / Translator / Speech / Azure OpenAI 整合、CNBC 爬蟲。
- `backend/data/finsight.sqlite3`：後端保存新聞原文、Azure Language 分析與翻譯快取的 SQLite 資料庫。

目前實際提供的爬蟲是 CNBC 科技新聞爬蟲。這個專案沒有股價行情 API；AI 的走勢判斷以新聞報導與文字分析為依據。

## 本機啟動

請依照 [後端設定與啟動說明](backend/README.md) 啟動 FastAPI，再依照 [前端啟動說明](frontend/README.md) 啟動 Vue。前端的 `/api` 請求會由 Vite 轉送至 `127.0.0.1:8000`。
