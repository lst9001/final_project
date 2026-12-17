# Stock Watch Agent v2.7.6｜Colab 專案展示版

[**開啟 Quick Start Colab**](https://colab.research.google.com/github/lst9001/final_project/blob/main/Stock_Watch_Quick_Start.ipynb) · [完整整合版](https://colab.research.google.com/github/lst9001/final_project/blob/86ab4b5c85add02edf66a7b7af67daa9fc5b6f6b/Stock_Watch_Integrated.ipynb)

新版僅改良 Notebook 包裝，不修改金融分析核心、七分頁或 GitHub Actions 排程。Quick Start 固定核心 commit `86ab4b5c85add02edf66a7b7af67daa9fc5b6f6b`（v2.7.5），原整合版保持原樣。核心 [離線 CI](https://github.com/lst9001/final_project/actions/runs/50074060941) 已通過；新版 Notebook 在 Colab 的實際啟動仍待驗證。

操作順序：01 初始化 → 02 Secrets → 03 健康檢查（完整 pytest 選用）→ 04 啟動 Gradio。05 Telegram、盤前預覽及 OCR 預設停用。程式碼採 Colab form metadata 收合，必要時可展開。預設 demo 合成資料；錄影前可建立 snapshot 真實資料快照。分享網址及密碼不可公開。詳細 Demo 流程在 Notebook。套件版本沿用 requirements.txt，並非完整鎖定依賴環境。

---

## 歷史版本紀錄（以下舊操作方式以新版說明為準）

# Stock Watch Agent v2.7.5

## v2.7.5 多策略回測
04 保留原單策略，新增三組可自訂均線與含相同交易成本的買入持有比較。開始／結束日期可空白，僅選擇已取得行情範圍；前期行情供均線暖機，回測期間初始空手，前一日訊號次日開盤成交，期末收盤平倉。提供資產、回撤、買賣訊號圖、交易明細、成本與無成本報酬差，以及規則式解讀。預設本金10萬元；模擬允許小數股，未完整納入股利、除權息、最低費用與流動性。原單策略買入持有基準仍未扣費，新多策略基準含費。快照模式重用已保存行情，不呼叫 LLM。所有其他分頁與排程不修改。

# Stock Watch Agent v2.7.4

## v2.7.4 財報閱讀介面
第三分頁優先顯示檢索證據，原文預覽改為前3頁原始 PDF 圖片（可點擊放大），保留表格、日期、幣別及欄位布局。純文字擷取移到預設收合的除錯區，採等寬字體。圖片由 PyMuPDF 本地渲染，不使用 LLM、OCR 或外部服務；官方資料單次下載供檢索及預覽，原有擷取及通知功能不變。預覽僅前3頁，其他證據頁碼需查看原 PDF。

# Stock Watch Agent v2.7.3

## v2.7.3 Telegram 手動通知修正
06 先掃描，再勾選確認發送；可選強制重送（不清除、不改寫去重紀錄）。連線測試使用 getMe/getChat，不發訊息。逐項顯示成功、重複略過、失敗及無資料，Telegram HTTP/API 錯誤遮蔽密鑰與聊天室 ID。手動發送重用同一 Gradio session 已掃描的資料、新聞及合併圖，不再查金融 API；改變模式、代號或分點設定須重掃。掃描階段需準備新聞及圖片。自動排程仍正常去重，失敗使工作流程報錯。籌碼分數表格顯示兩位小數。維持七分頁及無 LLM 快速版。

# Stock Watch Agent v2.7.2

## v2.7.2 快速展示版
保留七分頁、無 LLM、原排程。live 台股最多3筆並行，FinMind 連線3秒／讀取6秒（非整體硬期限），依資料類別快取5分鐘至24小時，日切換重新取得；部分失敗標示缺失。先顯示行情再整合其餘資訊，API 各項耗時見完整數據。回測只取得行情。錄影前按「預先建立第一檔股票真實快照」，完成後切換 snapshot，同一執行環境使用原始日期及捕捉時間，新聞亦保存；不可發送真實通知，盤前分頁須切換 demo/live。JSON 可下載留存，尚未提供跨執行階段上傳還原；快照不提交 GitHub。四個財報按鈕直接查詢對應行，一鍵擷取顯示候選數值與頁碼，期間／單位須人工核對；未找到不代表全文沒有。無法保證外部 API 或實際 Colab 速度。離線測試使用合成資料模擬 API。
# Stock Watch Agent v2.7.1｜快速 Demo 版

## v2.7.1 快速 Demo 版
七分頁保留，02 改為規則式快速研究，03 改為財報原文檢索。預設 demo 是合成行情；live 為外部資料，可能受網路影響。財報使用中英文金融詞彙＋TF-IDF、快取索引，表格與 OCR 預設關閉，不下載語意模型。網頁、Telegram 自然語言及盤後排程不再呼叫 LLM；保留底層舊模型程式供日後恢復及回歸測試。Groq 金鑰不需要，原金鑰可保留。生成式 AI 開發過程需用實際 Prompt 與結果截圖佐證；本版規則式報告不得稱為 LLM 生成。原 08:50／15:30 排程維持。建議以 2330 demo 展示圖表，再用真實 PDF 查詢毛利率；live 另行驗證。

[開啟 Colab](https://colab.research.google.com/github/lst9001/final_project/blob/main/Stock_Watch_Integrated.ipynb)

# Stock Watch Agent v2.6

**最新版：** 請先閱讀 [v2.6 部署與操作](RELEASE_v26.md)，或直接開啟 [整合版 Colab](https://colab.research.google.com/github/lst9001/final_project/blob/main/Stock_Watch_Integrated.ipynb)。以下為原有功能的補充說明，與新版有衝突時以新版為準。

# Stock Watch Agent v2｜操作說明

## Colab（推薦）
1. 開啟 https://colab.research.google.com/ ，上傳 Stock_Watch_Agent_v23.ipynb。
2. 按順序執行安裝、核心程式、模擬資料、四面向報告、回測、PDF 檢索、測試。Notebook 自帶程式，不需要另外上傳 agent.py。
3. 預設 demo 是固定種子合成資料，並非真實 2330 或 2317 歷史行情。
4. 若要使用真實資料，在左側 Secrets 新增 FINMIND_TOKEN、Groq（選用；程式映射為 GROQ_API_KEY）、TELEGRAM_BOT_TOKEN、TELEGRAM_CHAT_ID（選用），開啟 Notebook 存取權限。執行金鑰載入 cell，修改 MODE='live' 並重新執行分析。美股輸入 NVDA 等英文代號，目前只支援 yfinance 日線及新聞，不提供美股籌碼或基本面。
5. 開啟 AI 問答 cell 的 RUN_AI=True；API 可能計費。AI 工具只可使用指定觀察清單及已上傳 PDF。新聞僅 Google News RSS 標題、時間、連結，未讀全文，查詢精準度需人工確認。
6. 上傳文字型 PDF，設定 PDF_PATH；檢索使用字元 n-gram TF-IDF，能顯示頁碼與原文，AI 問答需另開 RUN_AI。掃描圖檔、複雜表格、跨頁財報未支援。
7. 推播：BotFather 建立 bot，先向 bot 發訊息，再用 Telegram Bot API getUpdates 查 chat_id（勿公開 token）；設定 SEND=True 且 live 模式才會發送。
8. 分享 Colab 時選擇知道連結者可檢視；清除含個資的輸出，勿將金鑰貼在程式碼。YouTube 示範影片與操作截圖需本人實際錄製。

## 本地／GitHub Actions
解壓後在資料夾執行 `pip install -r requirements.txt`、`pytest -q`、`python agent.py --mode demo`。真實模式：`python agent.py --mode live --symbols 2330 2317`。加入 `--broker` 才試取分點，需 API 權限；目前只查前一日，非交易日可能無資料。`--notify` 需 Telegram 金鑰且會真的發送。將資料夾內容上傳 GitHub repo 根目錄（含隱藏 .github），Settings → Secrets and variables → Actions 設定三個金鑰，Actions 手動執行 Stock scan 驗證。排程 UTC 07:30（台灣 15:30）週一至五；可能延遲、遇假日仍執行，來源未更新會顯示舊日期。未部署、未驗證遠端執行；不是全天候盤中監控。

## 功能與驗證邊界
- FinMind v4：價格/成交量、月營收年增、財報三率、法人累積與連續天數、外資持股、集保級距、融資券、借券賣出餘額、選用分點。資料集及部分欄位可能因 API 版本而異；真實回應未驗證，失敗列入 errors；不把借券成交當放空餘額。各表最新日期獨立，不保證同日，複合警示上線前需驗證資料新鮮度。集保級距為代理分類，分點不等於主力。法人淨額以來源原始單位（FinMind 常為股）顯示；融資券依來源單位。
- 籌碼分數：法人30%、大戶25%、融資20%、借券10%、背離15%，使用簡單 25/50/75 規則；缺值只按有效權重重算，覆蓋不足60%不給分。不是投資建議或勝率。
- 四面向報告：技術/基本/籌碼 JSON + 新聞標題及 AI 選用解讀；圖表包含均線、法人累積、股權分布。持股健康檢查是多檔觀察清單，不含成本、部位權重或完整除息追蹤。
- 回測：單檔多頭/空手均線策略，下一日開盤成交、期末收盤平倉、可調成本、MDD、Sharpe（無風險利率0、252日）、勝率、大盤比較未實作（benchmark 是同檔買入持有未扣費）。未處理除權息、停牌、漲跌停、整股限制，非真實可成交績效；不支援任意基本面選股回測。
- AI 工具選擇：Groq（OpenAI 相容介面） function calling，固定白名單，最多五輪；沒有 API key 時不假裝生成 AI 回答。新聞利多利空、原因分析依 AI 回答，不能確定因果。
- 測試結果見 test_results.txt：僅離線合成資料及本地 PDF；真實 FinMind、yfinance、RSS、Groq、Telegram、GitHub Actions 及 Colab 雲端尚待驗證。請依實際操作截圖佐證，不得宣稱全功能已驗證。

## 參考文件
FinMind https://finmind.github.io/tutor/TaiwanMarket/DataList/ ｜API https://api.finmindtrade.com/docs ｜Groq https://console.groq.com/docs/tool-use ｜Telegram https://core.telegram.org/bots/api ｜GitHub https://docs.github.com/actions

## Groq 免費方案
Colab Secret 名稱沿用 Groq，開啟存取權。AI 區塊設 RUN_AI=True，可在 demo 或 live 使用。預設 openai/gpt-oss-120b，可改 openai/gpt-oss-20b。使用 OpenAI SDK 但請求只送往 Groq，不需 OpenAI 金鑰。免費額度依帳號及模型而定：https://console.groq.com/docs/rate-limits 。429 時暫停後再試。

## v2.3 Gradio 介面（優先使用）
上傳 Stock_Watch_Agent_v23.ipynb 到 Colab，依序執行四個程式區塊（安裝、寫入核心、Secrets、測試），最後啟動介面。登入帳號 student，密碼由啟動區塊隨機產生或使用 GRADIO_PASSWORD。勿公開密碼或分享給陌生人；分享網址是臨時的，Colab 停止即失效。分享 Notebook 不會分享金鑰。demo 不需要金鑰；Groq AI 仍需 Groq secret。真實推播僅 live 且勾選確認。介面七分頁：綜合、AI、財報、回測、盤前市場、巡檢通知、排程說明。單股使用清單第一檔，多股巡檢使用全清單（最多十檔）。
本地：`pip install -r requirements.txt`、`pytest -q`、`python app.py`。原 GitHub Actions 排程保持獨立，部署時需完整 ZIP，未驗證實際部署。測試涵蓋 18 組原測試與 10 組介面測試，非真實 API 或 Colab 瀏覽器驗證。主要儀表板採 Plotly 中文互動圖表，回測圖仍為英文。Gradio 基礎驗證非正式生產環境安全控制。

新版：深色表格、八張摘要卡、成交量與股價互動圖、法人累積曲線及股權環形圖。缺資料不補造。

## v2.5 控制項與 Telegram
雙主題統一深色選項、核取方塊、按鈕、輸入框及分頁。核心分析及通知邏輯不變。
1. 透過 Telegram @BotFather 執行 /newbot 建立 Bot。將 token 存入 Colab Secrets 的 TELEGRAM_BOT_TOKEN。
2. 開啟新 Bot 聊天室並傳送 /start。使用 Bot API getUpdates 取得自己的 chat.id，存入 TELEGRAM_CHAT_ID。不要公開 token 或含 token 的網址。
3. 授權兩個 Secrets 的筆記本存取權，重新執行讀取金鑰的 cell，再啟動 Gradio。
4. 選 live、輸入觀察清單，在「06 盤後巡檢與通知」勾選確認，再按發送 Telegram。每次重新掃描全清單，即使沒有警示亦發送摘要，包含代號、日期、籌碼分數、警示、缺失資料。demo 禁止發送。
5. 自動通知：部署 ZIP 內 GitHub Actions，設定 repository Actions secrets FINMIND_TOKEN、TELEGRAM_BOT_TOKEN、TELEGRAM_CHAT_ID，修改 workflow 的 --symbols 清單。預設平日台灣時間 15:30，可能延遲；不是即時監控。排程通知含日期、警示、缺項，不含籌碼分數。兩種通知皆未包含完整 AI 新聞報告。

## v2.5 更新
- 資料時效：台北時間、五分鐘物件內快取、逐來源日期與估計交易日；平日18:00界線僅為保守估計，未核對交易所休市/停牌與官方公告，不保證最新。月營收按月份、集保按週、財報按季度檢查。不同日期法人/融資與股價不觸發複合警示。借券欄位增加 SBLShortSalesCurrentDayBalance。
- 新聞：公司名稱及代號、七日時間過濾、去重、卡片連結，仍只讀標題；完整新聞正文與利多利空分類未新增。
- 財報：手動上傳或嘗試取得 TWSE 公司資料 PDF（非完整財報），正式法說會仍需自行取得。自動下載未線上驗證。
- Telegram：Notebook 第六段啟動 owner-only polling，僅允許設定的私人聊天室，指令 /help。觀察清單存本地 JSON，Colab 重置會遺失；與 Gradio 清單獨立。/price、/chip 目前回傳綜合報告。自然語言透過 Groq，未線上驗證。停止 bot.stop.set()；勿同時使用其他 polling 或 webhook。Colab 關閉即停止。GitHub Actions 仍為獨立盤後排程，尚未部署；無常駐自動異常去重通知。
- 保留 v2.5 深色介面及原核心功能，沒有券商下單。所有測試為離線/Mock；不代表真實資料已驗證。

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
