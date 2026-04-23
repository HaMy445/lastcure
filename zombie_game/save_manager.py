"""
save_manager.py — Persistent save data (gold, unlocked weapons, level progress).
Stores data in a local JSON file.
"""

import json
import os

_SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save_data.json")

_DEFAULT = {
    "gold": 0,
    "unlocked_weapons": ["Pistol"],
    "highest_level": 1,
}


def load() -> dict:
    """Load save data from disk, returning defaults if missing."""
    if os.path.exists(_SAVE_FILE):
        try:
            with open(_SAVE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # Ensure all keys exist
            for k, v in _DEFAULT.items():
                if k not in data:
                    data[k] = v
            return data
        except (json.JSONDecodeError, IOError):
            pass
    return dict(_DEFAULT)


def save(data: dict):
    """Persist save data to disk."""
    with open(_SAVE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def add_gold(amount: int):
    """Add gold and save immediately."""
    data = load()
    data["gold"] += amount
    save(data)
    return data["gold"]


def unlock_weapon(name: str) -> bool:
    """Unlock a weapon if not already unlocked. Returns True if newly unlocked."""
    data = load()
    if name not in data["unlocked_weapons"]:
        data["unlocked_weapons"].append(name)
        save(data)
        return True
    return False


def set_highest_level(level: int):
    """Update highest level reached."""
    data = load()
    if level > data["highest_level"]:
        data["highest_level"] = level
        save(data)
