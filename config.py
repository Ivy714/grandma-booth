# config.py
# 全專案共用設定。路徑一律由專案根目錄推算，從哪個資料夾執行都找得到。
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------- 螢幕
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 320
FPS = 30
SCANLINES = True            # 復古 CRT 掃描線；若 Pi 上覺得卡，改成 False

# ------------------------------------------ 視覺主題：Retro Pixel × Taiwanese Comic
COLORS = {
    "background": (23, 27, 45),
    "primary": (232, 93, 93),
    "secondary": (255, 209, 102),
    "success": (112, 193, 165),
    "text": (255, 243, 214),
    "white": (255, 255, 255),
    # --- 以下是 A 新增的色票（像素畫面與漫畫對話框用）
    "ink": (18, 14, 28),            # 漫畫黑邊
    "panel": (36, 42, 70),          # 像素面板
    "panel_light": (58, 66, 104),
    "disabled": (84, 88, 110),
    "danger": (255, 80, 80),
}

# 四色 LED / 按鈕（名稱要和 B 的遊戲約定一致，由左到右：藍、綠、黃、紅）
COLOR_NAMES = ("blue", "green", "yellow", "red")
LED_COLORS = {
    "blue": (96, 150, 255),
    "green": (112, 193, 165),
    "yellow": (255, 209, 102),
    "red": (232, 93, 93),
}
LED_LABELS = {"blue": "藍", "green": "綠", "yellow": "黃", "red": "紅"}

# ---------------------------------------------------------------- 字型
FONT_DIR = PROJECT_DIR / "ui" / "fonts"
FONT_REGULAR = str(FONT_DIR / "NotoSansTC-Regular.ttf")
FONT_BOLD = str(FONT_DIR / "NotoSansTC-Bold.ttf")
# 像素字型：俐方體 11 號（SIL OFL）。字級請用 11 的倍數（11、22、33）才不會糊。
FONT_PIXEL = str(FONT_DIR / "Cubic_11.ttf")

# ---------------------------------------------------------------- 遊戲 / 拍貼參數
TOTAL_LEVELS = 10
PHOTO_COUNT = 4             # 一張紀念卡 4 格
COUNTDOWN_SECONDS = 3
IDLE_TIMEOUT_SEC = 45       # 結果、選對象、紀念卡、排行榜畫面閒置多久後回首頁

# ---------------------------------------------------------------- 路徑
ASSETS_DIR = PROJECT_DIR / "assets"
FRAMES_DIR = ASSETS_DIR / "frames"
CHARACTERS_DIR = ASSETS_DIR / "characters"
CAPTURES_DIR = PROJECT_DIR / "captures"      # 原始照片（不進版控）
CARDS_DIR = PROJECT_DIR / "cards"            # 紀念卡 JPG（不進版控）
FIXTURES_DIR = PROJECT_DIR / "tests" / "fixtures"
USB_SIM_DIR = PROJECT_DIR / "usb_sim"        # 模擬模式下代替 USB 隨身碟

# ---------------------------------------------------------------- 相框
# 新增相框：把 xxx.png 放進 assets/frames/，執行
#   python tools/make_frame_json.py assets/frames/xxx.png
# 再到這裡加一行即可。
FRAMES = {
    "grandma": "frame_grandma",     # 阿嬤的漫畫風格
    "lucky": "frame_lucky",         # 韓系藍底波點幸運框
    "classic": "frame_classic",     # 經典黑白報紙框
    "idol_v": "frame_idol_v",       # 偶像 V 專屬合照框
}

# ---------------------------------------------------------------- 合照對象
# order：選擇畫面的排列順序；frame：對應的相框 id
PARTNERS = {
    "grandma": {"name": "阿嬤", "frame": "grandma", "icon": "grandma"},
    "lucky": {"name": "韓系幸運框", "frame": "lucky", "icon": "clover"},
    "classic": {"name": "經典黑白框", "frame": "classic", "icon": "camera"},
    "idol_v": {"name": "偶像 V", "frame": "idol_v", "icon": "star"},
}
PARTNER_ORDER = ("grandma", "lucky", "classic", "idol_v")

# ---------------------------------------------------------------- 模擬模式鍵盤
# 沒有實體按鈕時：B / G / Y / R = 四色按鈕（由左到右），Enter = 開始鍵
KEY_TO_COLOR = {"b": "blue", "g": "green", "y": "yellow", "r": "red"}

# ---------------------------------------------------------------- GPIO（BCM 編號）
# 接線一律以這裡為準，實體針腳對照見 README.md 與 docs/wiring.md。
# 藍燈 Pin 32(GPIO12)、綠燈 Pin 31(GPIO6)、黃燈 Pin 29(GPIO5)、紅燈 Pin 40(GPIO21)
GPIO_LEDS = {"blue": 12, "green": 6, "yellow": 5, "red": 21}
# 藍鍵 Pin 35(GPIO19)、綠鍵 Pin 37(GPIO26)、黃鍵 Pin 33(GPIO13)、紅鍵 Pin 36(GPIO16)
GPIO_BUTTONS = {"blue": 19, "green": 26, "yellow": 13, "red": 16}
GPIO_START_BUTTON = 20   # 實體針 38（白色開始鍵）
GPIO_START_LED = None   # 已移除白色開始燈
# 螢幕（SPI 顯示 + 觸控）用掉的 BCM 腳位，實體針 26、24、21、19、23、11、18、22。
# 這些腳位不可以拿來接 LED 或按鈕；core/hardware.py 會在啟動時檢查。
SCREEN_GPIO = {7, 8, 9, 10, 11, 17, 24, 25}