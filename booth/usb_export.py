"""
把紀念卡複製到 USB 隨身碟。

    result = export_card(card_path)
    result.ok       # 是否成功
    result.message  # 可以直接顯示在畫面上的中文訊息

找 USB 的方式：掃描 /media 與 /run/media 底下「已掛載、可寫入」的資料夾。
Raspberry Pi OS 桌面版插上隨身碟會自動掛載到 /media/<使用者>/<磁碟名稱>。
模擬模式（sim=True）沒有隨身碟時，會複製到專案的 usb_sim/ 資料夾，讓流程可以跑完。
"""
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from config import USB_SIM_DIR

MOUNT_ROOTS = ("/media", "/run/media", "/mnt")
SKIP_NAMES = {"rootfs", "bootfs", "boot", "boot_fw", "writable"}   # 系統卡的分割區，不是隨身碟
SUBDIR = "grandma-booth"


@dataclass
class ExportResult:
    ok: bool
    message: str
    dest: Path = None


def find_usb_mounts(roots=MOUNT_ROOTS):
    found = []
    for root in map(Path, roots):
        if not root.is_dir():
            continue
        for first in sorted(root.iterdir()):
            # /media/<磁碟> 或 /media/<使用者>/<磁碟>
            candidates = [first] + (sorted(first.iterdir()) if first.is_dir() and not os.path.ismount(first) else [])
            for c in candidates:
                try:
                    if (c.is_dir() and os.path.ismount(c) and os.access(c, os.W_OK)
                            and c.name.lower() not in SKIP_NAMES):
                        found.append(c)
                except OSError:
                    continue
    return found


def export_card(card_path, sim=False, mounts=None):
    """mounts：測試時可以直接指定掛載點清單；平常不用傳。"""
    card_path = Path(card_path)
    if not card_path.exists():
        return ExportResult(False, "找不到紀念卡檔案")

    mounts = find_usb_mounts() if mounts is None else [Path(m) for m in mounts]
    simulated = False
    if not mounts:
        if not sim:
            return ExportResult(False, "未偵測到 USB 隨身碟（請確認隨身碟已插入並掛載）")
        mounts, simulated = [USB_SIM_DIR], True

    try:
        dest_dir = Path(mounts[0]) / SUBDIR
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / card_path.name
        shutil.copy2(card_path, dest)
        with open(dest, "r+b") as f:        # 讀寫模式開啟，Windows 與 Linux 皆可執行 fsync
            f.flush()
            os.fsync(f.fileno())
    except OSError as exc:
        return ExportResult(False, f"複製失敗：{exc.strerror or exc}")

    label = "（模擬）已複製到 usb_sim 資料夾" if simulated else "已複製到 USB 隨身碟"
    return ExportResult(True, label, dest)
