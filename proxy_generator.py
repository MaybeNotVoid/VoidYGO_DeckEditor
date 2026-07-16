import os
import json
import requests
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor

# A4 layout constants (59 x 86 mm card dimensions)
CARD_WIDTH = 59 * mm
CARD_HEIGHT = 86 * mm
COLS = 3
ROWS = 3
CARDS_PER_PAGE = COLS * ROWS

PAGE_WIDTH, PAGE_HEIGHT = A4
X_MARGIN = (PAGE_WIDTH - (COLS * CARD_WIDTH)) / 2
Y_MARGIN = (PAGE_HEIGHT - (ROWS * CARD_HEIGHT)) / 2

def get_hd_cache_path():
    """Get the path to the user's AppData/Roaming cache file dynamically."""
    appdata = os.environ.get("APPDATA")
    if not appdata:
        appdata = os.path.join(os.path.expanduser("~"), "AppData", "Roaming")
    
    target_dir = os.path.join(appdata, "VoidYGOEditor")
    os.makedirs(target_dir, exist_ok=True)
    return os.path.join(target_dir, "hd_cache.json")

def load_hd_cache():
    """Load HD cache list from AppData."""
    path = get_hd_cache_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_hd_cache(cache):
    """Save HD cache list to AppData."""
    path = get_hd_cache_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=4)
    except Exception as e:
        print(f"Error saving HD cache: {e}")

def get_card_image_hd(card_id, project_ignis_path, hd_cache):
    """
    Attempt HD image download and cache registration.
    Fallback to local file if download fails (per-card basis).
    """
    local_pics_dir = os.path.join(project_ignis_path, "pics")
    os.makedirs(local_pics_dir, exist_ok=True)
    local_path = os.path.join(local_pics_dir, f"{card_id}.jpg")
    
    cid_str = str(card_id)
    
    if hd_cache.get(cid_str) and os.path.exists(local_path):
        return local_path

    # Try fetching HD image from ygoprodeck CDN
    url = f"https://images.ygoprodeck.com/images/cards/{card_id}.jpg"
    try:
        response = requests.get(url, timeout=6)
        if response.status_code == 200:
            with open(local_path, "wb") as f:
                f.write(response.content)
            hd_cache[cid_str] = True
            return local_path
    except Exception as e:
        print(f"Failed download for card {card_id}: {e}")
        
    # Local fallback per card if network check fails
    if os.path.exists(local_path):
        return local_path

    return None

def draw_placeholder_card(canv, name, x, y):
    """
    Render a vector fallback card when card art is completely unavailable.
    """
    canv.setFillColor(HexColor("#F5F5F5"))
    canv.rect(x, y, CARD_WIDTH, CARD_HEIGHT, fill=1, stroke=1)
    
    canv.setStrokeColor(HexColor("#333333"))
    canv.setLineWidth(0.5 * mm)
    canv.rect(x + 1*mm, y + 1*mm, CARD_WIDTH - 2*mm, CARD_HEIGHT - 2*mm, fill=0, stroke=1)

    canv.setFillColor(HexColor("#111111"))
    canv.setFont("Helvetica-Bold", 8)
    
    words = name.split()
    lines = []
    current_line = []
    for word in words:
        test_line = " ".join(current_line + [word])
        if canv.stringWidth(test_line, "Helvetica-Bold", 8) > (CARD_WIDTH - 6*mm):
            if current_line:
                lines.append(" ".join(current_line))
                current_line = [word]
            else:
                lines.append(word)
                current_line = []
        else:
            current_line.append(word)
    if current_line:
        lines.append(" ".join(current_line))
        
    y_text = y + CARD_HEIGHT / 2 + (len(lines) * 4 * mm) / 2
    for line in lines:
        w = canv.stringWidth(line, "Helvetica-Bold", 8)
        canv.drawString(x + (CARD_WIDTH - w)/2, y_text, line)
        y_text -= 4.5 * mm

    canv.setFillColor(HexColor("#999999"))
    canv.setFont("Helvetica", 6)
    w_proxy = canv.stringWidth("PROXY / IMAGE MISSING", "Helvetica", 6)
    canv.drawString(x + (CARD_WIDTH - w_proxy)/2, y + 5*mm, "PROXY / IMAGE MISSING")

def generate_proxy_pdf(deck, card_db, project_ignis_path, output_pdf_path, download_callback=None):
    """
    Stitch deck card images into 3x3 grids on A4 pages.
    """
    card_list = []
    
    def add_group(group_dict):
        for card_id, qty in group_dict.items():
            for _ in range(qty):
                card_list.append(card_id)
                
    add_group(deck["monsters"])
    add_group(deck["spells"])
    add_group(deck["traps"])
    add_group(deck["extra"])
    add_group(deck["side"])
    
    if not card_list:
        return 0

    hd_cache = load_hd_cache()
    canv = canvas.Canvas(output_pdf_path, pagesize=A4)
    
    total_cards = len(card_list)
    for idx, card_id in enumerate(card_list):
        if download_callback:
            download_callback(idx + 1, total_cards)
            
        page_idx = idx // CARDS_PER_PAGE
        slot_idx = idx % CARDS_PER_PAGE
        
        col = slot_idx % COLS
        row = slot_idx // COLS
        
        x = X_MARGIN + col * CARD_WIDTH
        y = PAGE_HEIGHT - Y_MARGIN - (row + 1) * CARD_HEIGHT
        
        image_path = get_card_image_hd(card_id, project_ignis_path, hd_cache)
        card_name = card_db.get(card_id, {}).get("name", f"Unknown ({card_id})")
        
        if image_path:
            try:
                canv.drawImage(image_path, x, y, width=CARD_WIDTH, height=CARD_HEIGHT)
            except Exception as e:
                print(f"Error drawing image: {e}")
                draw_placeholder_card(canv, card_name, x, y)
        else:
            draw_placeholder_card(canv, card_name, x, y)
            
        # Draw light cutting guides on top of card edges
        canv.setStrokeColor(HexColor("#D0D0D0"))
        canv.setLineWidth(0.15 * mm)
        canv.rect(x, y, CARD_WIDTH, CARD_HEIGHT, fill=0, stroke=1)
        
        if slot_idx == CARDS_PER_PAGE - 1 and idx < total_cards - 1:
            canv.showPage()
            
    canv.save()
    save_hd_cache(hd_cache)
    return total_cards
