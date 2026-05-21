# GitHub Issue：投票貼文（Poll Post）

標題建議：`[Feature] Add poll posts with up to four options`

---

## 背景

Easy Social 使用者成長後，產品希望提升參與度與黏著度，新增「投票貼文」讓使用者發起議題並即時看到各選項比例。

## 使用情境

- 使用者發布投票貼文，輸入問題與 2–4 個選項。
- 其他使用者在 Feed／貼文詳情頁選擇一個選項並投票。
- 投票後畫面重新載入，顯示各選項票數與百分比。

## 問題說明

- 目前僅支援文字／媒體／轉發貼文，無法進行結構化投票。
- 需要伺服端儲存選項與投票紀錄，並限制每人每則投票貼文一票。

## Acceptance Criteria

1. 使用者可建立投票貼文：問題文字（`body`）必填；選項 2–4 個，內容自訂。
2. 投票貼文不支援同時上傳圖片／影片。
3. 登入使用者可對他人或自己的投票貼文投一票；重複投票顯示錯誤且不變更結果。
4. 投票後重新載入頁面，各選項顯示票數與百分比（總票數為 0 時皆為 0%）。
5. 投票貼文出現在 Feed、Explore、Profile、Post detail，並可留言、被轉發（repost 顯示原貼投票）。
6. 資料庫含 `poll`、`poll_option`、`poll_vote` 表；文件說明見 `docs/hw3-task3-poll-database.md`。
7. 測試：Unit（選項驗證、比例計算、唯一約束）、Integration（建立／投票／重複投票）、E2E（Selenium 建立 poll 並看到比例）。

## 非目標

- 改票、多選、截止時間、WebSocket 即時推送。
- 投票貼文附帶媒體。
