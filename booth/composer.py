"""
紀念卡合成。

    card_path = make_card(
        photo_paths,                      # 4 張照片，順序 = 相框由上到下
        frame_id="default",               # config.FRAMES 裡的 id
        result=GameResult(...),           # 可省略；有的話會把成績寫進相框的文字框
        partner_name="阿嬤",
    )

相框由「PNG（中間透明）+ 同名 JSON（視窗座標）」組成，加新相框不需要改這個檔案。
詳見 docs/frames.md。
"""
import json
import re
from config import CARDS_DIR, CHARACTERS_DIR, FONT_PIXEL, FRAMES, FRAMES_DIR, PARTNERS
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


@dataclass
class FrameSpec:
    frame_id: str
    png_path: Path
    size: tuple
    windows: list                      # [(x, y, w, h), ...] 由上到下
    text_boxes: dict = field(default_factory=dict)    # {"result": (x,y,w,h), "date": (...)}
    text_color: tuple = (40, 30, 60)
    character_box: tuple = None        # (x, y, w, h) 角色 PNG 疊合位置


_cache = {}


def load_frame_spec(frame_id="default"):
    if frame_id in _cache:
        return _cache[frame_id]
    if frame_id not in FRAMES:
        raise KeyError(f"沒有這個相框：{frame_id}（已註冊：{', '.join(FRAMES)}）")
    png = FRAMES_DIR / f"{FRAMES[frame_id]}.png"
    meta = png.with_suffix(".json")
    if not png.exists():
        raise FileNotFoundError(f"找不到相框圖片：{png}")
    if not meta.exists():
        raise FileNotFoundError(
            f"找不到相框設定：{meta.name}\n"
            f"請先執行：python tools/make_frame_json.py assets/frames/{png.name}"
        )
    data = json.loads(meta.read_text(encoding="utf-8"))
    size = tuple(data["size"])
    default_char_box = (max(0, size[0] - 250), max(0, size[1] - 310), 230, 290)
    raw_char_box = data.get("character_box")
    char_box = tuple(raw_char_box) if raw_char_box else default_char_box
    spec = FrameSpec(
        frame_id=frame_id,
        png_path=png,
        size=size,
        character_box=char_box,
        windows=[tuple(w) for w in data["windows"]],
        text_boxes={k: tuple(v) for k, v in data.get("text_boxes", {}).items()},
        text_color=tuple(data.get("text_color", (40, 30, 60))),
    )
    _cache[frame_id] = spec
    return spec


def window_aspect(frame_id="default"):
    """第一個視窗的寬高比。拍照畫面會照這個比例裁切，讓「預覽看到的 = 卡片上看到的」。"""
    x, y, w, h = load_frame_spec(frame_id).windows[0]
    return w / h


def crop_to_fit(photo, target_width, target_height):
    """等比例放大後置中裁切，填滿視窗，不會變形。"""
    ow, oh = photo.size
    scale = max(target_width / ow, target_height / oh)
    nw, nh = max(int(round(ow * scale)), target_width), max(int(round(oh * scale)), target_height)
    photo = photo.resize((nw, nh), Image.Resampling.LANCZOS)
    left, top = (nw - target_width) // 2, (nh - target_height) // 2
    return photo.crop((left, top, left + target_width, top + target_height))


def _fit_text(draw, text, box_w, box_h, max_size=44):
    """找出放得進文字框的最大字級（俐方體用 11 的倍數最清楚，放不下再縮小）。"""
    sizes = [s for s in (44, 33, 22, 16, 11) if s <= max_size]
    for size in sizes:
        font = ImageFont.truetype(FONT_PIXEL, size)
        if draw.textlength(text, font=font) <= box_w and size <= box_h:
            return font
    return ImageFont.truetype(FONT_PIXEL, 11)


def _draw_in_box(draw, text, box, color):
    x, y, w, h = box
    font = _fit_text(draw, text, w, h)
    tw = draw.textlength(text, font=font)
    draw.text(
        (x + (w - tw) / 2, y + (h - font.size) / 2),
        text, font=font, fill=color, stroke_width=1, stroke_fill=(255, 255, 255),
    )


def result_text(result, partner_name=None):
    if result is None:
        text = ""
    elif result.passed:
        text = "通關！"
    else:
        text = f"第{result.fail_level}關陣亡"
    if partner_name:
        text = f"{text}｜{partner_name}" if text else partner_name
    return text


def _safe(name):
    return re.sub(r"[^\w\u4e00-\u9fff-]+", "_", name or "player").strip("_") or "player"

def _resolve_character_png(partner_id=None, partner_name=None):
    pid = partner_id
    if not pid and partner_name:
        for k, info in PARTNERS.items():
            if info.get("name") == partner_name:
                pid = k
                break
    if not pid:
        return None
    candidate = CHARACTERS_DIR / f"{pid}.png"
    return candidate if candidate.exists() else None


def _paste_character(card, png_path, box):
    x, y, bw, bh = box
    char_img = Image.open(png_path).convert("RGBA")
    ow, oh = char_img.size
    scale = min(bw / ow, bh / oh)
    nw, nh = max(1, int(round(ow * scale))), max(1, int(round(oh * scale)))
    char_img = char_img.resize((nw, nh), Image.Resampling.LANCZOS)
    # 水平置中、底部對齊角色框下緣
    px = x + (bw - nw) // 2
    py = y + (bh - nh)
    layer = Image.new("RGBA", card.size, (0, 0, 0, 0))
    layer.paste(char_img, (px, py))
    return Image.alpha_composite(card, layer)


def make_card(photo_paths, frame_id="default", result=None, partner_name=None,
              out_dir=None, filename=None, partner_id=None):
    spec = load_frame_spec(frame_id)
    if len(photo_paths) != len(spec.windows):
        raise ValueError(
            f"相框「{frame_id}」需要 {len(spec.windows)} 張照片，收到 {len(photo_paths)} 張"
        )

    frame = Image.open(spec.png_path).convert("RGBA")
    card = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    for path, (x, y, w, h) in zip(photo_paths, spec.windows):
        photo = Image.open(path).convert("RGB")
        card.paste(crop_to_fit(photo, w, h), (x, y))
    card = Image.alpha_composite(card, frame)       # 相框在最上層，透明處露出照片
    char_png = _resolve_character_png(partner_id=partner_id, partner_name=partner_name)
    if char_png is not None and spec.character_box:
        card = _paste_character(card, char_png, spec.character_box)
    draw = ImageDraw.Draw(card)
    if "result" in spec.text_boxes:
        text = result_text(result, partner_name)
        if text:
            _draw_in_box(draw, text, spec.text_boxes["result"], spec.text_color)
    if "date" in spec.text_boxes:
        _draw_in_box(draw, datetime.now().strftime("%Y/%m/%d"), spec.text_boxes["date"], spec.text_color)

    out_dir = Path(out_dir) if out_dir else CARDS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    if filename is None:
        nick = _safe(getattr(result, "nickname", None))
        filename = f"card_{datetime.now():%Y%m%d_%H%M%S}_{nick}.jpg"
    out = out_dir / filename
    card.convert("RGB").save(out, quality=92)        # JPG 不支援透明，轉成 RGB
    return out
