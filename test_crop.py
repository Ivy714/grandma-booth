
from booth.composer import create_card

photo_paths = [
    "captures/originals/photo_1.jpg",
    "captures/originals/photo_2.jpg",
    "captures/originals/photo_3.jpg",
    "captures/originals/photo_4.jpg"
]

card = create_card(photo_paths)

card.save("cards/composer_test.jpg")

print("四格拍貼卡製作完成！")
