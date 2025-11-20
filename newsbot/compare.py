import json
import os
import logging
from typing import List, Dict
from .config import NEWS_FILE, OLD_NEWS_FILE

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def _safe_load(path: str) -> dict:
    if not os.path.exists(path):
        return {"news": []}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f) or {"news": []}
    except Exception as e:
        logger.exception("Failed reading %s: %s", path, e)
        return {"news": []}

def _safe_write(path: str, data: dict):
    try:
        dirname = os.path.dirname(path)
        if dirname and not os.path.exists(dirname):
            os.makedirs(dirname, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except Exception:
        logger.exception("Failed writing %s", path)

def get_new_items() -> List[Dict]:
    """
    Compare NEWS_FILE vs OLD_NEWS_FILE by title only (case-insensitive).
    Returns list of new items (as dicts).
    After comparison, rotates current NEWS_FILE into OLD_NEWS_FILE.
    """
    new_data = _safe_load(NEWS_FILE)
    old_data = _safe_load(OLD_NEWS_FILE)

    new_news = new_data.get("news", []) or []
    old_news = old_data.get("news", []) or []

    # Build title set from old (casefold for case-insensitive)
    old_titles = { (item.get("title","").strip().casefold()) for item in old_news }

    new_items = []
    for item in new_news:
        title = item.get("title", "").strip()
        if not title:
            continue
        key = title.casefold()
        if key not in old_titles:
            new_items.append(item)

    # Rotate: save current snapshot as old
    try:
        _safe_write(OLD_NEWS_FILE, new_data)
    except Exception:
        logger.exception("Failed to rotate news files")

    logger.info("Found %d new items", len(new_items))
    return new_items
