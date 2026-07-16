import os
import json

def get_appdata_dir():
    """Get the path to the user's AppData/Roaming folder dynamically."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        appdata = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    
    target_dir = os.path.join(appdata, "VoidYGOEditor")
    os.makedirs(target_dir, exist_ok=True)
    return target_dir

def get_settings_file_path():
    """Return the absolute path to the settings file."""
    return os.path.join(get_appdata_dir(), "settings.json")

DEFAULT_SETTINGS = {
    "full_name": "",
    "konami_id": "",
    "event_name": "",
    "project_ignis_path": r"C:\ProjectIgnis"
}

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
