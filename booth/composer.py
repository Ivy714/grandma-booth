
from PIL import Image, ImageDraw


# 拍貼卡尺寸
CARD_WIDTH = 800
CARD_HEIGHT = 1200


def crop_to_fit(photo, target_width, target_height):
    """
    將照片置中裁切成指定尺寸，不會拉伸變形。
    """

    original_width, original_height = photo.size

    # 計算填滿目標尺寸所需的縮放比例
    scale = max(
        target_width / original_width,
        target_height / original_height
    )

    # 按照比例縮放
    new_width = int(original_width * scale)
    new_height = int(original_height * scale)

    photo = photo.resize((new_width, new_height))

    # 計算中央裁切座標
    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2

    right = left + target_width
    bottom = top + target_height

    return photo.crop((left, top, right, bottom))



def create_card(photo_paths):
    """
    將四張照片組合成一張四格拍貼卡。
    """

    if len(photo_paths) != 4:
        raise ValueError("必須提供四張照片！")

    card = Image.new(
        "RGB",
        (CARD_WIDTH, CARD_HEIGHT),
        "#F3F0E9"
    )

    draw = ImageDraw.Draw(card)

    # 標題
    draw.text(
        (CARD_WIDTH // 2 - 50, 35),
        "OUR MEMORY",
        fill="#55534F"
    )

    # 照片框設定
    margin_x = 50
    start_y = 110
    photo_width = 700
    photo_height = 230
    gap = 20

    # 逐張處理照片
    for i, photo_path in enumerate(photo_paths):

        # 開啟照片
        photo = Image.open(photo_path).convert("RGB")

        # 依照照片框大小裁切
        photo = crop_to_fit(
            photo,
            photo_width,
            photo_height
        )

        # 計算照片放置位置
        x = margin_x
        y = start_y + i * (photo_height + gap)

        # 將照片貼到拍貼卡
        card.paste(photo, (x, y))

    return card
