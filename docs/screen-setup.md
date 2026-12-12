# Waveshare 3.5inch RPi LCD (A) 設定與驗證指南（待實機執行）

> **目前狀態：尚未在 Raspberry Pi 5 實機完成安裝與驗證。**
> 建議使用額外的 microSD 卡進行以下設定，保留原始系統卡作為備份。

## 1. 硬體規格與接線前提

* **螢幕型號：** Waveshare 3.5inch RPi LCD (A)，480×320，SPI 介面，XPT2046 電阻式觸控。
* **接線方式：** 使用 17 條公對母杜邦線連接 **實體 Pin 1–26**（完整對照表見 `docs/wiring.md`），完整保留 **實體 Pin 29–40** 給遊戲 LED 與按鈕。
* **通電前必查：** 確認螢幕 Pin 1（`3.3V`）與相鄰的 Pin 2（`5V`）未反接，且線長控制在 20cm 內並固定。

---

## 2. 先確認 Raspberry Pi OS 環境差異

在執行設定前，先透過 SSH 登入 Pi 5 確認系統版本與路徑（不假設已安裝 Desktop 桌面版）：

1. **確認開機設定檔路徑（Bookworm / Trixie 與舊版 Bullseye 不同）：**
   ```bash
   ls -l /boot/firmware/config.txt /boot/config.txt 2>/dev/null
   ```
   * 若存在 `/boot/firmware/config.txt`（Raspberry Pi OS Bookworm 及更新版本），後續一律修改此檔案。
   * 若僅存在 `/boot/config.txt`（舊版 Bullseye），則修改 `/boot/config.txt`。
2. **確認系統架構與核心版本：**
   ```bash
   uname -a
   cat /etc/os-release
   ```
3. **顯示伺服器約定：**
   * 專案使用 `SDL_VIDEODRIVER=x11` 搭配 `DISPLAY=:0` 輸出 480×320 全螢幕視窗。
   * 若安裝的是 Raspberry Pi OS Lite（無桌面環境），需安裝輕量 X11 套件；若安裝的是 Desktop 版且預設啟用 Wayland（labwc / wayfire），需確認 X11/Xorg 環境可用。

---

## 3. 待執行的驅動與 X11 設定步驟

### 步驟 A：安裝必要系統套件（適用 Lite 與 Desktop）

```bash
sudo apt update
sudo apt install -y \
  xserver-xorg xinit x11-xserver-utils \
  xserver-xorg-input-evdev xinput-calibrator \
  python3-pygame python3-picamera2 python3-gpiozero python3-lgpio
```

### 步驟 B：取得 Waveshare 3.5" (A) Device Tree Overlay

1. 下載 Waveshare 官方驅動包（僅取用 `waveshare35a.dtbo`，**勿直接執行舊版一鍵腳本以免覆蓋 Pi 5 相機設定**）：
   ```bash
   git clone [https://github.com/waveshare/LCD-show.git](https://github.com/waveshare/LCD-show.git) ~/LCD-show
   sudo cp ~/LCD-show/waveshare35a-overlay.dtb /boot/firmware/overlays/waveshare35a.dtbo
   ```
   *(若系統為舊版路徑，目標資料夾改為 `/boot/overlays/waveshare35a.dtbo`。)*

### 步驟 C：設定開機檔（保留 Pi 5 相機支援）

編輯 `/boot/firmware/config.txt`，確認包含以下設定：

```ini
dtparam=spi=on
dtoverlay=waveshare35a:rotate=90
```

> **Pi 5 重要提醒：** 務必確認檔案中**保留** `dtoverlay=vc4-kms-v3d`（不可刪除或註解），否則 `Picamera2` 將無法偵測相機硬體。

### 步驟 D：設定 Xorg 輸出至 SPI Framebuffer（`/dev/fb1`）

1. 儲存後重開機，確認 SPI 螢幕裝置節點出現：
   ```bash
   sudo reboot
   # 重開機後檢查（應看到 /dev/fb1 與 /dev/input/event*）
   ls -l /dev/fb* /dev/input/event*
   ```
2. 建立 `/etc/X11/xorg.conf.d/99-fbdev.conf`，指定 X11 使用 SPI 螢幕的 Framebuffer：
   ```bash
   sudo mkdir -p /etc/X11/xorg.conf.d
   sudo tee /etc/X11/xorg.conf.d/99-fbdev.conf > /dev/null << 'EOF'
   Section "Device"
       Identifier "Waveshare35A"
       Driver "fbdev"
       Option "fbdev" "/dev/fb1"
   EndSection
   EOF
   ```

---

## 4. 待執行的實機驗證步驟

完成上述設定後，依序執行以下檢查（尚未執行，待上機驗證）：

1. **啟動 X11 並執行螢幕顯示與中文字型測試：**
   ```bash
   cd ~/grandma-booth
   source .venv/bin/activate
   DISPLAY=:0 SDL_VIDEODRIVER=x11 xinit "$(which python3)" tests/test_screen.py -- :0 -nocursor
   ```
   * **驗收標準：** 480×320 畫面滿版顯示於 3.5 吋螢幕、無明顯閃爍、繁體中文正常顯示非方塊。

2. **XPT2046 觸控座標校正：**
   ```bash
   DISPLAY=:0 xinput_calibrator
   ```
   * 依序點擊螢幕四角準星後，將終端機輸出的 `Section "InputClass" ... EndSection` 寫入 `/etc/X11/xorg.conf.d/99-calibration.conf` 並重啟 X11 驗證點擊位置是否精準。

3. **執行主程式正式模式：**
   ```bash
   DISPLAY=:0 SDL_VIDEODRIVER=x11 xinit "$(which python3)" main.py --fullscreen -- :0 -nocursor
   ```