# GitHub Issue：註冊流程圖形驗證碼（CAPTCHA）

請在 GitHub 建立 **New Issue**，標題可為：`[Security] Add image CAPTCHA to registration`，內文可貼上以下內容（可依需要微調）。

---

## 背景

Easy Social 已上線，但註冊流程沒有人機驗證，導致自動化腳本可大量建立帳號，垃圾內容與濫用風險上升。

## 問題說明

- 註冊表單僅驗證欄位格式與唯一性，**沒有區分人類與機器人**。
- 攻擊者可用程式連續呼叫 `POST /auth/register` 建立大量假帳號。
- 需要 **伺服端驗證** 的圖形驗證碼，避免只靠前端隱藏欄位等可繞過手段。

## 目標

在 **註冊** 流程加入圖形驗證碼：使用者須正確輸入與圖片一致的驗證碼才能完成註冊；錯誤或略過驗證碼時不得建立帳號。

## Acceptance Criteria

1. **註冊頁** 顯示驗證碼圖片（PNG），並有輸入欄位；可選「重新整理圖片」以取得新驗證碼。
2. **伺服端** 產生隨機驗證字串、繪製圖片，並以 **signed session**（或同等安全機制）保存正確答案；**不得**僅依賴前端或明文 query 傳遞答案。
3. 使用者送出註冊表單時：
   - 驗證碼正確且其他欄位合法 → 建立使用者並登入（行為與現有 MVP 一致）。
   - 驗證碼錯誤 → 顯示明確錯誤訊息，**不建立**使用者。
   - 未先載入驗證碼圖片（無 session 答案）即送出 → 顯示錯誤，**不建立**使用者。
4. **登入** 流程不需 CAPTCHA（本需求僅限註冊）。
5. **測試**：
   - Unit：驗證碼字串／圖片產生等可測邏輯。
   - Integration：`POST /auth/register` 在錯誤／缺漏驗證碼時失敗、正確時成功。
   - E2E（Selenium）：註冊表單在錯誤驗證碼時無法進入 Feed；正確流程仍可註冊並發文（測試環境可使用固定測試用驗證碼設定，**不得**出現在 production 設定）。
6. **Production** 不得啟用測試用固定驗證碼；僅在 `TESTING` 或明確測試設定下使用。

## 非目標（此 Issue 不包含）

- 第三方 reCAPTCHA / hCaptcha 整合（可留待後續 Issue）。
- 對登入、發文、留言等其他表單全面加 CAPTCHA。

## 技術備註（實作完成後可寫在 PR 描述）

- 新增 `GET /auth/captcha.png` 回傳 `image/png`，`Cache-Control: no-store`。
- 註冊表單新增 `captcha` 欄位；比對時建議使用常數時間字串比對（例如 `secrets.compare_digest`）。
- 依賴：Pillow 用於產圖。

---

建立 Issue 後，請開分支 **`captcha`** 實作，並以 Pull Request 合併回 `main`。
