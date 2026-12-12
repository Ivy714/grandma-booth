"""
用 tests/fixtures 的假照片，快速合成一張紀念卡來看相框的樣子。
改了相框、文字框位置之後，執行這個看結果。

    python tools/make_sample_card.py              # 預設相框
    python tools/make_sample_card.py math         # 指定相框 id（config.FRAMES 裡的名稱）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from booth.composer import load_frame_spec, make_card  # noqa: E402
from config import FIXTURES_DIR  # noqa: E402
from core.models import GameResult  # noqa: E402

frame_id = sys.argv[1] if len(sys.argv) > 1 else "classic"
count = len(load_frame_spec(frame_id).windows)
photos = sorted(FIXTURES_DIR.glob("photo_*.jpg"))
if not photos:
    sys.exit("找不到測試照片，請先執行：python tools/create_test_photos.py")
photos = (photos * count)[:count]                         # 照片不夠就重複使用
out = make_card(photos, frame_id, GameResult(nickname="測試", fail_level=7), "阿嬤",
                filename=f"sample_{frame_id}.jpg")
print("已產生：", out)
