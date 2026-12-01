from booth.camera import capture_four_photos
from booth.composer import create_card

# 模擬拍攝四張照片
photo_paths = capture_four_photos()

# 合成拍貼卡
create_card(photo_paths)