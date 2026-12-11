"""
從相框 PNG 的透明區域自動偵測「相片視窗」，寫出同名 .json。

用法：
    python tools/make_frame_json.py assets/frames/frame_default.png
    python tools/make_frame_json.py assets/frames/*.png

只在「新增或修改相框時」執行一次，執行期的程式不需要 numpy / scipy。
需要的套件（開發用）：pip install numpy scipy Pillow

產生的 JSON：
{
  "size": [寬, 高],
  "windows": [[x, y, w, h], ...],       # 由上到下、由左到右排序
  "text_boxes": {"result": [x, y, w, h], "date": [x, y, w, h]}   # 可選，手動補上
}
已存在的 JSON 裡的 text_boxes 會被保留，不會被覆蓋。
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

MIN_AREA = 4000  # 小於這個面積的透明區域視為雜點，不當成相片視窗


def detect_windows(png_path):
    im = Image.open(png_path).convert("RGBA")
    alpha = np.asarray(im)[:, :, 3]
    labels, count = ndi.label(alpha == 0)
    windows = []
    for i, sl in enumerate(ndi.find_objects(labels), start=1):
        area = int((labels[sl] == i).sum())
        if area < MIN_AREA:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        # 碰到圖片邊緣的透明區域（例如相框外圍的留白）不是相片視窗
        if x0 == 0 or y0 == 0 or x1 == im.width or y1 == im.height:
            continue
        windows.append([x0, y0, x1 - x0, y1 - y0])
    windows.sort(key=lambda w: (w[1], w[0]))
    return list(im.size), windows


def main(paths):
    if not paths:
        print(__doc__)
        return 1
    for p in paths:
        p = Path(p)
        size, windows = detect_windows(p)
        out = p.with_suffix(".json")
        data = {}
        if out.exists():
            data = json.loads(out.read_text(encoding="utf-8"))
        data["size"] = size
        data["windows"] = windows
        data.setdefault("text_boxes", {})
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{p.name}: {size[0]}x{size[1]}，偵測到 {len(windows)} 個相片視窗 -> {out.name}")
        for w in windows:
            print("   ", w)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
