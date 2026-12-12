# Pi 與螢幕到手後的第一次驗證（M1）

螢幕是 **Waveshare 3.5inch RPi LCD (A)**。驅動步驟請看官方頁面 https://www.waveshare.com/wiki/3.5inch_RPi_LCD_(A) ，
安裝過程記錄在 `docs/screen-setup.md`。

A 的程式到目前為止**只在筆電上用模擬模式測過**（56 個自動測試、整個流程可以走完）。
下面這些項目都還沒在實機驗證，請在 Pi 上逐項檢查，結果記在 `docs/test-log.md`。

## 0. 準備

```bash
git clone <repo-url> && cd grandma-booth
python3 -m venv --system-site-packages .venv && source .venv/bin/activate
pip install -r requirements.txt
sudo apt install -y python3-picamera2      # 通常已內建
python -m unittest discover -s tests       # 先確認測試都過
```

## 1. 螢幕（UI1、UI2、UI3）

```bash
python main.py --sim --fullscreen
```

| 檢查 | 預期 | 不對時 |
|---|---|---|
| 畫面有顯示，且是 480×320 全螢幕 | 首頁標題與按鈕完整 | 確認 Waveshare 驅動、X11 設定 |
| 中文像素字清楚 | 22 字級可讀；字級 11 的小字（標語）較小，看不清就改大 | 調 `ui/screens.py` 對應的 font size |
| 手指點按鈕位置準確 | 點哪裡亮哪裡 | 重新校正觸控 |
| 按鈕「按下去」有反應 | 按下變深、放開才切換畫面 | 看 `PixelButton.handle_event` |
| 畫面流暢 | 首頁地板格線順順地捲動 | 把 `config.SCANLINES` 改成 False，再看 FPS |

**沒畫面或黑屏**：試試 `SDL_VIDEODRIVER=x11 python main.py --sim --fullscreen`（這是推測的解法，沒有實機驗證過）。

## 2. 相機（PB1、PB4）

```bash
python main.py --fullscreen          # 不加 --sim，使用真實相機
```

`booth/camera.py` 的 `PiCamera` 是依 picamera2 的用法寫的，**還沒有實機測試過**。請檢查：

| 檢查 | 預期 | 不對時 |
|---|---|---|
| 進到拍貼畫面有看到自己 | 預覽左右翻轉（像鏡子） | 確認 `get_frame()` 沒有丟例外 |
| 顏色正確 | 膚色不是藍的 | 把 `PiCamera.SWAP_RB` 改成 `False` |
| 預覽 FPS | 肉眼不卡頓（約 15 FPS 以上） | 降低 `PiCamera(size=...)` 的解析度，例如 (800, 600) |
| 拍照有存檔 | `captures/session_*/shot_1.jpg` 存在，可以開啟 | 看終端機的錯誤訊息 |
| 拍照瞬間不卡太久 | 閃光後 1 秒內回到畫面 | 同上，降低解析度 |

量到的 FPS 與解析度請寫進 `docs/test-log.md`，這是 PB4 的交付成果。

## 3. USB（PB8）

插上隨身碟，確認它掛載在哪裡：

```bash
ls /media/*          # 應該看到 /media/<使用者>/<磁碟名稱>
```

跑完一輪遊戲，紀念卡畫面應該顯示「已複製到 USB 隨身碟」，檔案在隨身碟的 `grandma-booth/` 資料夾。
拔掉隨身碟再跑一輪，應該顯示「沒有偵測到 USB 隨身碟」與「再試一次 USB」按鈕。

## 3.5 實體 LED 與按鈕

接好線、通過 `docs/wiring.md` 的通電前檢查之後：

```bash
python tools/hardware_check.py
```

依序點亮四色 LED 與白色開始燈，再請你逐顆按按鈕。LED 顏色、位置或按鈕反應不對，先對照 `docs/wiring.md`，再看 `config.py`。

## 4. 完整流程

`python main.py --fullscreen`，用鍵盤的 R / Y / B / G 玩一輪（或點螢幕上的色塊）。
連續跑三輪不重開機，記錄有沒有越來越卡（記憶體）。

## 發現問題時

先記錄「現象、照片、錯誤訊息」再處理，寫進 `docs/test-log.md`。
