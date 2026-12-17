# Stock Watch Agent v2.6｜部署與操作

本版保留 v2.5 核心、盤前分析、深色 Gradio、財報檢索、策略回測、Telegram 雙向對話及原排程。只做研究與通知，不串接真實下單。

## GitHub 自動通知
1. Repository → Settings → Secrets and variables → Actions：保留 `FINMIND_TOKEN`、`TELEGRAM_BOT_TOKEN`、`TELEGRAM_CHAT_ID`，新增 `GROQ_API_KEY`（與 Colab 的 `Groq` 是同一把金鑰；不要公開）。缺少 Groq 金鑰或模型超額時仍會發送數據報告。
2. Actions → Offline tests v2.6：這是無金鑰、無推播的測試工作流程。Actions → Stock scan → Run workflow 會真的發送盤後報告，原本清單仍是 2330、2317；可修改 `.github/workflows/monitor.yml` 的 `--symbols`。
3. 保留台灣時間平日 08:50 盤前及 15:30 盤後。盤前僅在台股交易日 08:30 至 09:00 發送，逾時略過；GitHub 排程不能保證準時。盤後仍沿用週一至週五設定，遇休市／資料尚未公布應讀取資料日期與警示。
4. 每檔股票會傳送中文數據報告（必要時分段）、新聞標題及 Groq 摘要、PNG 均線與法人趨勢圖。原有 report.json 保留。AI 只讀新聞標題，不能確認股價變動因果。
5. GitHub Actions 快取 `.stockwatch_state` 保存已成功送達項目的雜湊與公共集保歷史，不存金鑰、聊天 ID 或完整私人報告。盤後以日期、股票、警示集合、報告區段為鍵；盤前以當日日期為鍵。相同鍵略過，失敗重試只補未成功區段。快取失效、程序在傳送與記錄間中斷、不同 Colab 執行環境可能重複，非 exactly-once 保證。若新增警示，視為新事件可再送。

## Colab / Telegram
開啟 `Stock_Watch_Integrated.ipynb`，依序執行安裝、建立程式、讀取 Secrets、離線測試、啟動介面。現有四組 Secrets 保留，Colab `Groq` 映射為 `GROQ_API_KEY`。
- Gradio 第 05 分頁「盤前市場」：指標表、國際股市及夜盤柱狀圖、VIX 風險與綜合方向，demo 明確標示合成資料。
- 啟動第 6 節 Telegram 監聽後，`/premarket` 可查詢市場快照；非試撮時段不查昨日資料替代，也無法回放雲端已發送的當日試撮快照。`/stock`、`/chip`、`/price`、`/report` 共用完整中文數據格式；`/ai` 保留自然語言工具呼叫。關閉 Colab 後互動回覆停止，GitHub 排程仍可獨立運作。勿同時啟動多份 polling。
- 手動通知須在 live 模式且勾選確認；demo 不可推播。Colab 本地通知紀錄與 GitHub 雲端快取不共享。重開執行環境後可能遺失，勿同時用兩個平台手動發同一報告。

## 資料與免費額度
- 集保：FinMind 無有效資料時嘗試免費 TDCC 官方 CSV（https://data.gov.tw/dataset/11452；https://opendata.tdcc.com.tw/getOD.ashx?id=1-5），僅計 1–15 級，排除差異調整及合計。大額 >400 張，小額 ≤10 張，比例以集保庫存為分母。備援 CSV 通常只有最新一期；第一次沒有前週資料時不算變化／該項評分。後續以快取累積最多八期，不憑空生成歷史。原本 FinMind 分點仍為選用付費項目。
- 來源日期分列，行情13:30、其他日頻18:00為保守門檻；交易日曆若無法使用會退回平日估計。集保週資料、營收月份及財報季度不是當日發布時間；資料日期合理不等於與官方即時核對。免費試撮仍可能無權限，未覆蓋股票不計入，覆蓋率不足60%不投票。VIX 只衡量風險，不參與方向投票。
- 股票及新聞共用五分鐘程序快取；TDCC 15 分鐘、盤前預覽 20 秒；快取有容量限制。自動摘要預設 `openai/gpt-oss-20b`（環境變數 `GROQ_REPORT_MODEL` 可調），每次上限650 completion tokens，最多四次／10分鐘，429 暫停兩分鐘；互動工具呼叫沿用原本120B與最多五輪。此為應用程式自訂保護，不代表 Groq 官方實際免費配額。
- 新增 11 組離線測試與原 40 組回歸測試。已驗證解析、Mock 推播與AI、圖表、UI回呼、盤前時段檢查。真實 TDCC、FinMind、Groq、Telegram 圖片傳送、Actions 快取及 Colab 公開網址須線上驗證；未假造成功結果。新聞仍僅標題、財報仍為文字 PDF、回測仍為固定均線策略、美股完整基本面與籌碼尚未支援。

## Gradio 分頁順序
- 01 綜合儀表板
- 02 Groq AI 研究
- 03 財報 RAG
- 04 策略回測
- 05 盤前市場
- 06 盤後巡檢與通知
- 07 排程與限制

分頁編號與 Notebook 執行區塊編號不同。第 5 個 Notebook 程式區塊仍為啟動 Gradio；第 6 個為 Telegram 監聽；第 7 個為盤前預覽。

## v2.6.1 財報修正
03 財報 RAG：選擇來源、上傳文字 PDF（或官方公司資料）、輸入原始語言關鍵字，可直接按「AI 財報分析（Groq）」取得答案及證據，不必切換分頁。檢索仍為字元 TF-IDF，非語意向量搜尋；無證據時不呼叫模型。AI 單次請求失敗時保留原文。02 工具階段仍最多五輪，相同工具參數重用結果，達上限後額外一次無工具摘要。官方公司資料仍非完整財報；不保證自動取得最新法說會。真實 Groq 與 PDF 內容須實測。

## v2.7 Hybrid RAG
03 財報分頁支援中英文金融詞彙擴展、字元 TF-IDF、選用本地 BAAI/bge-m3 多語言模型（首次需下載，CPU 較慢）、PDF 頁數/字元/表格/OCR 診斷、前3頁預覽、中文證據表格。文件及向量索引僅保留在程序記憶體（各最多4份），不寫入 GitHub 快取。語意失敗退回文字搜尋並提示。表格使用 PyMuPDF find_tables，掃描 OCR 選用，需 Tesseract eng+chi_tra；不保證表格結構與數字正確。Groq 仍單次生成，原文證據保留。02 文件工具也使用詞彙擴展，但預設不載入語意模型。官方公司資料仍非正式最新財報。模型、OCR、外部 API 需實際驗證，離線測試不下載模型。
Colab 選用安裝：`%pip install sentence-transformers`；OCR：`!apt-get -qq install tesseract-ocr tesseract-ocr-eng tesseract-ocr-chi-tra`，必要時設定 TESSDATA_PREFIX 為語言資料目錄。

## v2.7.1 快速 Demo 版
七分頁保留，02 改為規則式快速研究，03 改為財報原文檢索。預設 demo 是合成行情；live 為外部資料，可能受網路影響。財報使用中英文金融詞彙＋TF-IDF、快取索引，表格與 OCR 預設關閉，不下載語意模型。網頁、Telegram 自然語言及盤後排程不再呼叫 LLM；保留底層舊模型程式供日後恢復及回歸測試。Groq 金鑰不需要，原金鑰可保留。生成式 AI 開發過程需用實際 Prompt 與結果截圖佐證；本版規則式報告不得稱為 LLM 生成。原 08:50／15:30 排程維持。建議以 2330 demo 展示圖表，再用真實 PDF 查詢毛利率；live 另行驗證。

## v2.7.2 快速展示版
保留七分頁、無 LLM、原排程。live 台股最多3筆並行，FinMind 連線3秒／讀取6秒（非整體硬期限），依資料類別快取5分鐘至24小時，日切換重新取得；部分失敗標示缺失。先顯示行情再整合其餘資訊，API 各項耗時見完整數據。回測只取得行情。錄影前按「預先建立第一檔股票真實快照」，完成後切換 snapshot，同一執行環境使用原始日期及捕捉時間，新聞亦保存；不可發送真實通知，盤前分頁須切換 demo/live。JSON 可下載留存，尚未提供跨執行階段上傳還原；快照不提交 GitHub。四個財報按鈕直接查詢對應行，一鍵擷取顯示候選數值與頁碼，期間／單位須人工核對；未找到不代表全文沒有。無法保證外部 API 或實際 Colab 速度。離線測試使用合成資料模擬 API。