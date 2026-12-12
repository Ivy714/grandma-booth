"""
從相框 PNG 的透明區域自動偵測「相片視窗」，寫出同名 .json。

用法：
    python tools/make_frame_json.py assets/frames/frame_default.png
    python tools/make_frame_json.py assets/frames/*.png
    python tools/make_frame_json.py assets/frames/frame_grandma.png --min-width-ratio 0.35

只在「新增或修改相框時」執行一次，執行期的程式不需要 numpy / scipy。
需要的套件（開發用）：pip install numpy scipy Pillow

產生的 JSON：
{
  "size": [寬, 高],
  "windows": [[x, y, w, h], ...],       # 由上到下、由左到右排序
  "text_boxes": {"result": [x, y, w, h], "date": [x, y, w, h]}   # 可選，手動補上
}
已存在的 JSON 裡的 text_boxes、text_color 等設定會被保留，不會被覆蓋。
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

MIN_AREA = 4000                # 小於這個面積的透明區域視為雜點，不當成相片視窗
DEFAULT_MIN_WIDTH_RATIO = 0.35  # 排除人物貼邊切出的狹窄角落（寬度需達最大視窗的 35% 以上）
DEFAULT_MIN_AREA_RATIO = 0.15   # 透明像素面積需達最大視窗的 15% 以上


def detect_windows(
    png_path,
    min_area=MIN_AREA,
    min_width_ratio=DEFAULT_MIN_WIDTH_RATIO,
    min_area_ratio=DEFAULT_MIN_AREA_RATIO,
):
    im = Image.open(png_path).convert("RGBA")
    alpha = np.asarray(im)[:, :, 3]
    labels, _ = ndi.label(alpha == 0)
    candidates = []
    for i, sl in enumerate(ndi.find_objects(labels), start=1):
        area = int((labels[sl] == i).sum())
        if area < min_area:
            continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        # 碰到圖片邊緣的透明區域（例如相框外圍的留白）不是相片視窗
        if x0 == 0 or y0 == 0 or x1 == im.width or y1 == im.height:
            continue
        candidates.append((x0, y0, x1 - x0, y1 - y0, area))

    if not candidates:
        return list(im.size), []

    max_w = max(c[2] for c in candidates)
    max_area = max(c[4] for c in candidates)
    windows = [
        [x, y, w, h]
        for x, y, w, h, area in candidates
        if w >= max_w * min_width_ratio and area >= max_area * min_area_ratio
    ]
    windows.sort(key=lambda w: (w[1], w[0]))
    return list(im.size), windows


def parse_args(argv):
    p = argparse.ArgumentParser(description="從相框 PNG 自動偵測相片視窗並產生同名 JSON")
    p.add_argument("paths", nargs="*", help="相框 PNG 路徑")
    p.add_argument(
        "--min-area", type=int, default=MIN_AREA,
        help=f"最小透明像素面積（預設 {MIN_AREA}）",
    )
    p.add_argument(
        "--min-width-ratio", type=float, default=DEFAULT_MIN_WIDTH_RATIO,
        help=f"視窗寬度相對最大視窗的最小比例（預設 {DEFAULT_MIN_WIDTH_RATIO}）",
    )
    p.add_argument(
        "--min-area-ratio", type=float, default=DEFAULT_MIN_AREA_RATIO,
        help=f"透明面積相對最大視窗的最小比例（預設 {DEFAULT_MIN_AREA_RATIO}）",
    )
    return p.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    if not args.paths:
        print(__doc__)
        return 1
    for raw_path in args.paths:
        p = Path(raw_path)
        size, windows = detect_windows(
            p,
            min_area=args.min_area,
            min_width_ratio=args.min_width_ratio,
            min_area_ratio=args.min_area_ratio,
        )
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