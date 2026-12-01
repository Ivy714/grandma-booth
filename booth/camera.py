
import time
from pathlib import Path


# 專案根目錄
PROJECT_DIR = Path(__file__).resolve().parent.parent

# 測試照片資料夾
TEST_PHOTOS_DIR = PROJECT_DIR / "captures" / "originals"

# 拍攝張數與倒數秒數
PHOTO_COUNT = 4
COUNTDOWN_SECONDS = 3


def countdown(photo_number):
    """
    模擬拍照倒數。
    """
    print(f"\nPHOTO {photo_number} / {PHOTO_COUNT}")

    for seconds in range(COUNTDOWN_SECONDS, 0, -1):
        print(seconds)
        time.sleep(1)

    print("拍攝完成！")


def capture_four_photos():
    """
    模擬連續拍攝四張照片，回傳照片路徑。
    """

    photo_paths = []

    for i in range(1, PHOTO_COUNT + 1):
        countdown(i)

        photo_path = TEST_PHOTOS_DIR / f"photo_{i}.jpg"

        if not photo_path.exists():
            raise FileNotFoundError(
                f"找不到測試照片：{photo_path}"
            )

        photo_paths.append(photo_path)

    print("\n四張照片拍攝完成！")

    return photo_paths
