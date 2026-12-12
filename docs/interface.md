# 模組介面約定（QA1 草案，待 A、C 確認）

沿用 README 第 4、5、7 節。以下新增硬體操作介面供整合使用，尚非三人定稿。

## 硬體

`Hardware(sim=True)` 不使用 GPIO；`Hardware(sim=False)` 使用 gpiozero，BCM 腳位依 config.py（實機前由 C 確認）。按鈕上拉、50 ms 防彈跳（暫定）。顏色 ID：red、yellow、blue、green；開始鍵 start。模擬鍵 R/Y/B/G/Enter。

- `led_on(color)`、`led_off(color)`、`all_off()`：控制燈號。
- `led_state`：目前四色燈號狀態，UI 可讀取。
- `feed_event(event)`：A 的 pygame 主迴圈轉交鍵盤事件（模擬模式）。
- `read_button(timeout=0, pump=None)`：回傳按鈕 ID 或 None；timeout 單位秒，None 代表無限等待。pump 為選用的 UI 事件處理回呼；預設非阻塞查詢。
- `clear_buttons()`：清空累積按鈕事件；播放序列期間應忽略輸入，作答前清空。
- `wait_start(timeout=None, pump=None)`：等待開始鍵，回傳 bool。
- `close()`：關閉燈號及釋放 GPIO；支援 with。

pygame 事件由 A 主迴圈統一讀取，避免不同模組搶事件。若遊戲採同步流程，等待及播放期間需定期呼叫 UI pump，避免畫面卡住；實際回呼規格待確認。

## 遊戲與拍貼（README 原介面，尚未實作）

`run_game(hw, levels, dialogue, on_event)` 回傳結果；暱稱傳入方式、on_event 內容及取消行為待 A/B 確認。`get_partners(result)` 回傳角色 ID 清單；`run_booth(partner_id, result)` 回傳紀念卡路徑。

結果欄位：nickname (str)、max_level (int，最高抵達關卡)、passed (bool)、fail_level (int 或 None，通關時 None)、duration_sec (float)。

`levels.json` 由 C 負責：十個項目，level、length、flash_ms、gap_ms、timeout_s。不修改 C 的檔案。

`dialogue.json`：intro 為字串陣列；pass、fail 以字串關卡編號 1–10 對應字串陣列；此為 B 現有劇本格式，與 README 的失敗區間草案不同，待共同確認。拍貼及離場台詞為額外資料。角色 ID 與後續解鎖門檻待 A/B 確認，前兩關失敗僅可與阿嬤合照。

## 資料系統（README 原介面，尚未實作）

`publish(topic, payload)` 不可因 MQTT 異常阻塞遊戲。JSON 主題：game/start（暱稱、時間）、game/level（關卡、是否通過）、game/result（結果所有欄位）、photo/saved（檔名、合照對象）。

`save_play(result, partner, photo_file)` 寫入 SQLite plays 表：id、nickname、max_level、passed、fail_level、duration_sec、partner、photo_file、created_at。Python 唯一寫入，Node-RED 只讀取與呈現。

## 驗收

Windows：`python tests/test_leds.py --sim`、`python tests/test_buttons.py --sim`。實機通電檢查通過後才省略 --sim 執行，由 C 記錄結果。
