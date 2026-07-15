import os
import json

# Local settings storage path in AppData
SETTINGS_PATH = r"C:\Users\aless\AppData\Roaming\VoidYGOEditor\settings.json"

DEFAULT_SETTINGS = {
    "full_name": "",
    "konami_id": "",
    "event_name": "",
    "project_ignis_path": r"C:\ProjectIgnis"
}

def get_settings_file_path():
    """Ensure directory exists and return file path."""
    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    return SETTINGS_PATH

def load_settings():
    """Load settings from JSON, fallback to defaults on error."""
    path = get_settings_file_path()
    if not os.path.exists(path):
        return DEFAULT_SETTINGS.copy()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            settings = DEFAULT_SETTINGS.copy()
            settings.update(data)
            return settings
    except Exception:
        return DEFAULT_SETTINGS.copy()

def save_settings(settings):
    """Save settings to JSON file."""
    path = get_settings_file_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving settings: {e}")
        return False
