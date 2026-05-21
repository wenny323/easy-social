# 投票貼文資料庫設計

## ER 關係

- `user` 1 — N `post`
- `post` 1 — 0..1 `poll`（`poll.post_id` UNIQUE）
- `poll` 1 — N `poll_option`（每則投票 2–4 列，`position` 0–3）
- `poll` 1 — N `poll_vote`
- `user` 1 — N `poll_vote`
- `poll_option` 1 — N `poll_vote`（每票指向一個選項）
- `post` 可 `repost_of_id` 指向另一則 `post`（轉發不複製 poll）

## 資料表

### `post`（既有，擴充）

| 欄位 | 型態 | 說明 |
|------|------|------|
| `post_kind` | VARCHAR(20), NOT NULL, default `'standard'` | `'standard'` 或 `'poll'` |

**Check constraint `ck_post_has_content`**（更新後）：

- 一般貼文：`length(body) > 0` OR `media_filename IS NOT NULL` OR `repost_of_id IS NOT NULL`
- 投票貼文：`post_kind = 'poll'` AND `length(body) > 0`

### `poll`

| 欄位 | 型態 | 約束 |
|------|------|------|
| `id` | INTEGER | PRIMARY KEY |
| `post_id` | INTEGER | FK → `post.id`, UNIQUE, NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |

### `poll_option`

| 欄位 | 型態 | 約束 |
|------|------|------|
| `id` | INTEGER | PRIMARY KEY |
| `poll_id` | INTEGER | FK → `poll.id`, NOT NULL |
| `label` | VARCHAR(200) | NOT NULL |
| `position` | SMALLINT | NOT NULL（0–3） |
| | | UNIQUE (`poll_id`, `position`) |

### `poll_vote`

| 欄位 | 型態 | 約束 |
|------|------|------|
| `id` | INTEGER | PRIMARY KEY |
| `poll_id` | INTEGER | FK → `poll.id`, NOT NULL |
| `option_id` | INTEGER | FK → `poll_option.id`, NOT NULL |
| `user_id` | INTEGER | FK → `user.id`, NOT NULL |
| `created_at` | TIMESTAMPTZ | NOT NULL |
| | | UNIQUE (`poll_id`, `user_id`) — 每人每則投票一票 |

## 查詢流程範例

1. **建立投票**：INSERT `post`（`post_kind='poll'`, `body=問題`）→ INSERT `poll` → INSERT 2–4 筆 `poll_option`。
2. **投票**：驗證 `option_id` 屬於該 `poll_id` → INSERT `poll_vote`（若違反 UNIQUE 則拒絕）。
3. **顯示比例**：`SELECT option_id, COUNT(*) FROM poll_vote WHERE poll_id = ? GROUP BY option_id`；百分比 = `count / total * 100`（`total=0` 時各選項 0%）。

## 部署

執行 `task setup-supabase`（或測試環境 `db.create_all()`）會建立新表。既有 `post` 列預設 `post_kind='standard'`，不受影響。
