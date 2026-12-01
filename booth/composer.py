
from pathlib import Path
from PIL import Image


# 專案根目錄
PROJECT_DIR = Path(__file__).resolve().parent.parent

# 拍貼框路徑
FRAME_PATH = PROJECT_DIR / "assets" / "frames" / "frame_default.png"

# 成品輸出路徑
OUTPUT_DIR = PROJECT_DIR / "cards"

# 四個透明照片窗口的位置
# 格式：(x, y, width, height)
PHOTO_WINDOWS = [
    (80, 254, 423, 241),
    (80, 572, 423, 231),
    (80, 888, 423, 239),
    (80, 1205, 423, 238),
]


def crop_to_fit(photo, target_width, target_height):
    """
    自動縮放並置中裁切照片，填滿指定窗口。
    保持比例，不會拉伸變形。
    """

    original_width, original_height = photo.size

    scale = max(
        target_width / original_width,
        target_height / original_height
    )

    new_width = int(original_width * scale)
    new_height = int(original_height * scale)

    photo = photo.resize(
        (new_width, new_height),
        Image.Resampling.LANCZOS
    )

    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2

    return photo.crop((
        left,
        top,
        left + target_width,
        top + target_height
    ))


def create_card(photo_paths):
    """
    將四張照片填入透明窗口，
    再疊上拍貼框，輸出完整 JPG。
    """

    if len(photo_paths) != 4:
        raise ValueError("必須提供四張照片！")

    if not FRAME_PATH.exists():
        raise FileNotFoundError(
            f"找不到拍貼框：{FRAME_PATH}"
        )

    # 讀取拍貼框
    frame = Image.open(FRAME_PATH).convert("RGBA")

    # 建立透明底圖，尺寸與拍貼框相同
    card = Image.new("RGBA", frame.size, (0, 0, 0, 0))

    # 將四張照片放入各自窗口
    for photo_path, window in zip(photo_paths, PHOTO_WINDOWS):

        x, y, width, height = window

        photo = Image.open(photo_path).convert("RGB")

        # 自動適配窗口
        photo = crop_to_fit(photo, width, height)

        # 貼在底圖上
        card.paste(photo, (x, y))

    # 最後才疊上紫色拍貼框
    card = Image.alpha_composite(card, frame)

    # JPG 不支援透明，因此轉成 RGB
    card = card.convert("RGB")

    # 建立輸出資料夾
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = OUTPUT_DIR / "composer_test.jpg"

    card.save(output_path, quality=95)

    print(f"拍貼卡製作完成：{output_path}")

    return output_path
