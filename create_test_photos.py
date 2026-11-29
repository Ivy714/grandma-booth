
from PIL import Image, ImageDraw

# 測試照片的尺寸
width = 600
height = 400

# 四張測試照片的顏色
colors = [
    ("#F4A6A6", "PHOTO 1"),
    ("#A6C8F4", "PHOTO 2"),
    ("#A6DDB5", "PHOTO 3"),
    ("#F4D6A6", "PHOTO 4"),
]

for i, (color, label) in enumerate(colors, start=1):
    image = Image.new("RGB", (width, height), color)
    draw = ImageDraw.Draw(image)

    draw.text((width // 2 - 35, height // 2), label, fill="black")

    image.save(f"captures/originals/photo_{i}.jpg")

print("四張測試照片建立完成！")
