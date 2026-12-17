# Stock Watch Agent v2.7.6

智慧金融資訊整合 × 個股風險監控 × 自動化通知

[**開啟正式 Colab（Quick Start）**](https://colab.research.google.com/github/lst9001/final_project/blob/57e5893ab4707f1249e2a6d08acafce07784c016/Stock_Watch_Quick_Start.ipynb) · [完整整合版（備用）](https://colab.research.google.com/github/lst9001/final_project/blob/86ab4b5c85add02edf66a7b7af67daa9fc5b6f6b/Stock_Watch_Integrated.ipynb) · [自動化測試](https://github.com/lst9001/final_project/actions)

本專案協助股票研究者整合分散的金融資訊、辨識異常訊號、比較歷史交易策略及接收每日通知。以 ChatGPT 輔助開發，Python 負責確定性計算；目前展示版不執行即時 LLM 推論或大型語意模型。僅供研究，無股價預測、券商串接或真實下單。

## 快速開始

1. 開啟正式 Colab；依序執行 01 初始化、02 Secrets、03 健康檢查、04 啟動 Gradio。
2. 使用執行結果中的臨時網址，以 student 及本次密碼登入。不要公開密碼或含個資的輸出；結束後停止執行階段。
3. 預設 demo 為合成資料，不需金鑰；live 使用外部資料。錄影可先建立 2330 真實快照，再切換 snapshot。快照只在同一執行環境可用，不是即時行情。
4. 05 Telegram 監聽、盤前預覽、OCR 選用，預設不啟用；完整版 pytest 可在 03 勾選執行。

Quick Start 固定核心 commit `86ab4b5c85add02edf66a7b7af67daa9fc5b6f6b`（v2.7.5），展示版固定 commit `57e5893ab4707f1249e2a6d08acafce07784c016`；套件沿用 requirements.txt，並非完整鎖定依賴。Gradio 顯示核心版本 v2.7.5 屬正常。完整整合版保留作備援；主要提交請使用 Quick Start。

## 七大功能

| 分頁 | 用途 |
|---|---|
| 01 綜合儀表板 | 技術、基本、籌碼及消息面，真實快照、資料日期與品質 |
| 02 快速研究 | Python 規則式中文報告與新聞標題 |
| 03 財報原文檢索 | 中英詞彙擴展、TF-IDF、四項候選指標、原文頁碼及前3頁 PDF 預覽 |
| 04 策略回測 | 單策略及三組均線與買入持有比較、資產/回撤曲線、交易明細及成本 |
| 05 盤前市場 | 美股、VIX、試撮、台指期夜盤，方向與風險提示 |
| 06 盤後巡檢與通知 | 多檔複合警示、JSON 報告、Telegram 連線測試與逐項發送狀態 |
| 07 排程與限制 | 雲端排程與資料限制 |

## 金鑰與 Telegram

在 Colab 左側 Secrets 設定並授權筆記本存取；GitHub Actions 使用 repository Settings → Secrets and variables → Actions，各自設定。

| 金鑰 | 用途 |
|---|---|
| FINMIND_TOKEN | 真實台股資料 |
| TELEGRAM_BOT_TOKEN | BotFather 建立機器人後取得 |
| TELEGRAM_CHAT_ID | 私人聊天室識別值 |
| GRADIO_PASSWORD | 選用自訂網頁密碼（僅 Colab） |

Groq 不需設定；舊 LLM 核心保留供研究及回歸測試。勿提交秘密值、私人資料或帶有登入資訊的 Notebook 執行輸出。

第06頁必須 live、先掃描、勾選確認才可真正發送；demo/snapshot 禁止推播。手動強制重送略過本次去重，不修改原紀錄。Telegram 連線測試只讀取 Bot 與聊天室，不保證發送權限。05A 選用雙向監聽；不要同時啟動多份 polling。支援 /stock、/chip、/news、/premarket、/report 等查詢，/ai 停用。

## 自動化排程

- 台灣時間週一至五 08:50：`.github/workflows/premarket.yml`，交易日 08:30–09:00 才發送。
- 台灣時間週一至五 15:30：`.github/workflows/monitor.yml`，預設 2330、2317，可調整 --symbols。休市或來源未更新時應核對資料日期。
- GitHub Actions 可延遲執行，不保證準時。兩者不需 Colab 持續開啟；手動 Run workflow 可能真的發送通知。
- `.stockwatch_state` 保存送達雜湊及公共集保歷史，Colab 與雲端不共享。去重不是絕對一次送達保證。

## 專案架構

| 檔案 | 責任 |
|---|---|
| Stock_Watch_Quick_Start.ipynb | 正式啟動入口及 Demo 指南 |
| Stock_Watch_Integrated.ipynb | 完整內嵌備援版 |
| agent.py / app.py | 核心分析、Gradio 介面 |
| speed.py / freshness.py | 快取、平行查詢、快照、時效檢查 |
| rag.py / documents.py | 財報檢索及 PDF 預覽 |
| backtest_compare.py | 多策略回測 |
| news_tools.py | 新聞標題及來源 |
| premarket.py / v26.py / bot.py | 盤前、報告及 Telegram |
| requirements.txt / requirements-premarket.txt | 完整與盤前工作流程依賴 |
| AGENTS.md | AI 輔助開發規範 |
| test_*.py / .github/workflows/ | 回歸測試與自動化 |

## 本地執行及測試

```bash
python -m pip install -r requirements.txt
python -m pytest -q
python app.py
```

盤前獨立部署可使用 `pip install -r requirements-premarket.txt`；僅預覽：`python premarket.py`（外部資料）。舊語意檢索研究若需恢復，另行安裝 sentence-transformers>=3.0；正式展示不使用此模型。

v2.7.6 [離線 CI](https://github.com/lst9001/final_project/actions/runs/50076116242) 已通過，包括 pytest。離線測試、合成資料及 Mock 不能證明所有真實 API、Colab、排程與通知皆成功。最新清理後的結果請查看 Actions。

## 使用限制

- FinMind 權限與來源更新可能造成缺項；集保採官方 TDCC 備援，僅計1–15級。籌碼分數是未校準規則評分，非上漲機率。新聞只讀標題，不能確認因果。美股僅日線及新聞。
- 試撮權限可能不足，無昨日資料替代，覆蓋不足不參與方向判斷；VIX 僅風險提示。盤前綜合判斷未回測。
- 財報預覽限前3頁、文件15MB/100頁；候選數字必須核對期間及單位；表格解析與 OCR 選用。
- 多策略回測以昨日訊號次日開盤成交、期末平倉，同期間、同成本；日期只能從現有行情選擇。簡化小數股、無完整除權息、最低手續費或流動性模擬。單策略舊基準未扣費，多策略新基準含費。歷史績效不代表未來。
- 未來規劃：股價趨勢預測、多 Agent 策略、投資組合管理、風險限制及模擬交易，再評估券商 API。尚未實作。

## 版本與開發紀錄

歷史版本與舊操作文件保留於 [Git 歷史](https://github.com/lst9001/final_project/tree/57e5893ab4707f1249e2a6d08acafce07784c016)；本分支僅保留正式使用與備援檔案。原本的 v2.7.6 固定版 Colab 連結不變。
