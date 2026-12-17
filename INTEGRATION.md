# 整合版 v2.6

請參考 [RELEASE_v26.md](RELEASE_v26.md)。每日盤前及盤後工作流程維持 08:50／15:30（台灣時間）。Gradio 與 Telegram 互動由 Colab 執行；GitHub Actions 負責獨立排程。

# 整合部署

Colab 上傳 Stock_Watch_Integrated.ipynb，依序執行前四節；第五節啟動 Gradio，第六節啟動 Telegram 雙向回覆，第七節盤前預覽。盤前尚未加入 Gradio 分頁或 Telegram 查詢指令。

GitHub：將本資料夾內容（含 .github）上傳至 repository 根目錄。設定 FINMIND_TOKEN、TELEGRAM_BOT_TOKEN、TELEGRAM_CHAT_ID 為 Actions Secrets。預設分別於台灣 08:50、15:30 觸發。盤前只在交易日且開盤前發送，盤後原設定週一至週五，尚未新增休市過濾。修改 monitor.yml 的 --symbols 設定盤後清單。兩個 workflow 均須位於預設分支。

本次合併了原有程式及兩份排程；補上 exchange-calendars 依賴，避免盤後 pytest 全部測試時缺少盤前套件。原有測試紀錄分別保存，未重新完整執行測試，未部署或驗證真實 API。
