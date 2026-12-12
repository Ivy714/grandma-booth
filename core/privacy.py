"""Local photo retention. Never traverses USB or fixture directories."""
import logging
import re
import time
from pathlib import Path

from config import CAPTURES_DIR, CARDS_DIR

log = logging.getLogger(__name__)
RETENTION_SECONDS = 24 * 60 * 60
_SESSION = re.compile(r"session_\d{8}_\d{6}")
_SHOT = re.compile(r"shot_\d+\.jpg", re.IGNORECASE)
_CARD = re.compile(r"card_\d{8}_\d{6}_.+\.jpg", re.IGNORECASE)


def _safe_dir(path):
    return path.is_dir() and not path.is_symlink() and not getattr(
        path, 'is_junction', lambda: False)()


def _remove(path):
    try:
        if path.is_symlink() or not path.is_file():
            return 0
        path.unlink()
        return 1
    except OSError as exc:
        log.warning("Photo cleanup failed: %s", exc)
        return 0


def _empty_dir(path):
    try:
        path.rmdir()
    except OSError:
        pass


def cleanup_originals(photo_paths, captures_dir=CAPTURES_DIR):
    """Call only after successful card creation; delete exact session shots."""
    root = Path(captures_dir).absolute()
    count = 0
    if not _safe_dir(root):
        return count
    for item in photo_paths:
        path = Path(item).absolute()
        parent = path.parent
        if (parent.parent != root or not _SESSION.fullmatch(parent.name)
                or not _SHOT.fullmatch(path.name) or not _safe_dir(parent)):
            continue
        count += _remove(path)
        _empty_dir(parent)
    return count


def cleanup_expired(captures_dir=CAPTURES_DIR, cards_dir=CARDS_DIR,
                    now=None, retention_seconds=RETENTION_SECONDS):
    """Run at startup or when idle, never during active photo capture."""
    cutoff = (time.time() if now is None else now) - retention_seconds
    count = 0

    def expired(path):
        try:
            return (not path.is_symlink() and path.is_file()
                    and path.stat().st_mtime <= cutoff)
        except OSError as exc:
            log.warning("Photo age check failed: %s", exc)
            return False

    try:
        root = Path(captures_dir)
        if _safe_dir(root):
            for session in root.iterdir():
                if not _SESSION.fullmatch(session.name) or not _safe_dir(session):
                    continue
                for shot in session.iterdir():
                    if _SHOT.fullmatch(shot.name) and expired(shot):
                        count += _remove(shot)
                _empty_dir(session)
    except OSError as exc:
        log.warning("Capture cleanup failed: %s", exc)
    try:
        root = Path(cards_dir)
        if _safe_dir(root):
            for card in root.iterdir():
                if _CARD.fullmatch(card.name) and expired(card):
                    count += _remove(card)
    except OSError as exc:
        log.warning("Card cleanup failed: %s", exc)
    return count
