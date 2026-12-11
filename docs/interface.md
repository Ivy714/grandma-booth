# 模組介面約定

> 這份文件是 README 第 5 節的完整版。**改動前請 A、B、C 三人同意。**
> 程式裡的對應檔案：`core/models.py`（遊戲結果與 GameSession）、`integration.py`（A 的整合層）。

## 為什麼和 README 的草案不一樣？

README 草案寫的是 `run_game(...)`：呼叫一次，卡住直到整場遊戲結束。
但畫面在遊戲進行中必須持續更新（LED 鏡像、阿嬤對話、關卡指示），如果遊戲函式一直卡著，
pygame 的畫面與觸控就會凍結。所以改成「**畫面每一幀輪詢遊戲狀態**」的非阻塞介面。

## 1. GameResult（B 產生 → A 使用）

| 欄位 | 型別 | 說明 |
|---|---|---|
| `nickname` | str | 玩家暱稱 |
| `max_level` | int | 最高抵達的關卡（從 1 開始） |
| `passed` | bool | 是否通關 |
| `fail_level` | int 或 None | 失敗的關卡，通關為 None |
| `duration_sec` | float | 遊玩秒數 |

`result.to_dict()` 就是 MQTT `game/result` 的內容。

## 2. GameSession（`game/memory_game.py` 已實作）

`MemoryGame` 由同學的遊戲邏輯（`Engine`）包裝而成，**不需要參數就能建立**，具備：

| 名稱 | 說明 |
|---|---|
| `total_levels` | 總關卡數，10 |
| `level` | 目前關卡，從 1 開始 |
| `phase` | `intro` / `showing` / `input` / `level_pass` / `failed` / `finished` |
| `flash_color` | `showing` 時目前亮的顏色（`red` `yellow` `blue` `green`），否則 None |
| `input_progress` | `(已輸入幾個, 這關總共幾個)` |
| `message` | 目前要顯示的阿嬤台詞，可為空字串 |
| `result` | `finished` 時才有值（GameResult） |
| `start()` | 開始一場遊戲 |
| `update(dt)` | 推進時間（秒）。**畫面每一幀都會呼叫，裡面不可以 sleep 或卡住** |
| `press(color)` | 玩家按了某個顏色。實體按鈕、觸控色塊與模擬鍵盤都走這一條 |

**實體按鈕與 LED 不在遊戲裡，由 `main.py` 透過 `core/hardware.py` 統一處理**：
按鈕按下會呼叫 `press(color)`（或開始鍵 `start_pressed()`），LED 依畫面的 `led_color()` 亮。
遊戲因此是純邏輯，可以不接硬體測試。

**難度**（同學的設計）：序列是累積式，開頭 4 個、每過一關加 1 個 → 第 1 關 5 個、第 10 關 14 個；
亮燈／熄燈秒數見 `game/memory_game.py` 的 `TIMINGS`；沒有作答時限。

**階段順序：** `intro` → `showing` → `input` → `level_pass`（回到 `showing` 進下一關）或 `failed` → `finished`。
答錯會先停在 `failed` 約 1.5 秒（阿嬤罵人），通關第 10 關會先停在 `level_pass` 約 1.2 秒（阿嬤稱讚）。

**結果欄位的定義（以專案為準）：** `max_level` 是「抵達的關卡」，第 5 關答錯時是 5（不是「過了 4 關」）；
通關時 `max_level` 是 10、`fail_level` 是 None。

`MemoryGame(autoplay=True, fail_at=N)` 是開發用：自動答題並在第 N 關故意答錯，給截圖與示範使用。

## 3. 其他函式

| 位置 | 函式 | 沒有時 |
|---|---|---|
| `game/memory_game.py` | `get_partners(result)` → `["grandma", "idol_a", ...]`，依 `game/unlock_rules.json` | 內建預設規則 |
| `game/memory_game.py` | `get_intro_line()` → 開場台詞字串，依 `game/dialogue.json` | 內建台詞 |
| `core/events.py` | `publish(topic, payload)` | 不發佈 |
| `core/storage.py` | `save_play(result, partner, photo_file)`、`get_top_scores(limit)` | 不存檔、排行榜顯示假資料 |
正式硬體模式下，core/events.py 與 core/storage.py 必須已實作；其中 MQTT 連線或發佈失敗時僅記錄警告，不會讓遊戲當機。
合照對象的 id 必須是 `config.PARTNERS` 裡有的名稱。
**這些函式失敗（丟出例外）都不會讓遊戲當機**，A 的整合層會記錄警告後繼續。

## 4. MQTT 主題

| 主題 | 時機 | 內容 |
|---|---|---|
| `game/start` | 玩家開始遊戲 | `{"time": "2026-12-20T14:03:11"}` |
| `game/level` | 每關結束（含第 10 關通關） | `{"level": 3, "passed": true}` |
| `game/result` | 遊戲結束 | GameResult 的所有欄位 |
| `photo/saved` | 紀念卡存好 | `{"file": "card_....jpg", "partner": "grandma"}` |

## 5. 相機（A）

`booth/camera.py`：`make_camera(sim)` → `start()` / `get_frame()` / `capture(path)` / `stop()`。
`get_frame()` 回傳 `pygame.Surface`（RGB、未鏡像）；預覽鏡像由畫面處理，存檔不鏡像。

## 6. 紀念卡（A）

`booth/composer.py`：`make_card(photo_paths, frame_id, result, partner_name, partner_id=None)` → JPG 路徑。
照片張數必須等於相框的視窗數。相框的新增方式見 `docs/frames.md`。

## 7. 畫面狀態

```
WELCOME → BRIEFING → PLAY → RESULT → CHOOSE_PARTNER → BOOTH → CARD → WELCOME
WELCOME ⇄ LEADERBOARD
```

RESULT、CHOOSE_PARTNER、CARD、LEADERBOARD 閒置 `IDLE_TIMEOUT_SEC` 秒（預設 45）會自動回首頁。
PLAY 與 BOOTH 不會逾時。
