# Charter — finlab-db

## 目標（one line）
已暫停的台灣股市量化分析資料庫，存放 FinLab 爬取的 pickle 快照（價格、法人、本益比等），供回測腳本離線查詢，保留原狀不再更新。

## 不做的事（scope boundaries）
- 不新增資料來源或爬蟲腳本
- 不升級 Python 依賴或重構 ETL 流程
- 不對接即時行情或線上 API
- 不建立 Web UI 或 API 服務

## 成功樣貌
維持目前資料快照狀態，現有 pickle 檔案可被外部回測腳本讀取。不做新開發。

## 技術邊界
- Python + pandas；資料以 pickle 格式儲存於根目錄
- config.py 定義資料檔案對應表，不改動
- 無 Web 層、無資料庫、無排程更新
