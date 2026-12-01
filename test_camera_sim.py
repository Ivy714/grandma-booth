
from booth.camera import capture_four_photos

# 模擬拍攝四張照片
photo_paths = capture_four_photos()

# 顯示回傳結果
print("\n取得的照片路徑：")

for path in photo_paths:
    print(path)

print(f"\n總共取得 {len(photo_paths)} 張照片")
