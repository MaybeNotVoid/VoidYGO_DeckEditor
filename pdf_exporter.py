import io
import base64
import pypdf
from deck_parser import get_sorted_list_with_names
from pdf_data import DECKLIST_PDF_B64

def parse_date(date_str):
    """
    Parse a date string into (month, day, year).
    Supports formats like YYYY-MM-DD, DD/MM/YYYY, MM/DD/YYYY.
    """
    month, day, year = "", "", ""
    if not date_str:
        return month, day, year

    normalized = date_str.replace("/", " ").replace("-", " ").replace(".", " ")
    parts = normalized.split()
    
    if len(parts) == 3:
        if len(parts[0]) == 4:
            year = parts[0]
            month = parts[1]
            day = parts[2]
        elif len(parts[2]) == 4:
            year = parts[2]
            p1, p2 = parts[0], parts[1]
            try:
                val1 = int(p1)
                val2 = int(p2)
                if val1 > 12 and val2 <= 12:
                    day, month = p1, p2
                elif val2 > 12 and val1 <= 12:
                    month, day = p1, p2
                else:
                    # Default to European (DD/MM/YYYY)
                    day, month = p1, p2
            except ValueError:
                day, month = p1, p2
        else:
            month, day, year = parts[0], parts[1], parts[2]

    return month, day, year

def get_last_initial(full_name):
    """
    Get the first letter of the last name.
    """
    if not full_name:
        return ""
    parts = full_name.strip().split()
    if parts:
        return parts[-1][0].upper()
    return ""

def export_deck_to_pdf(deck, card_db, player_info, output_path):
    """
    Fill the tournament registration PDF form and write to output_path.
    Loads the template from the embedded base64 data.
    """
    # Load and decode embedded PDF template
    pdf_bytes = base64.b64decode(DECKLIST_PDF_B64)
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    
    writer = pypdf.PdfWriter()
    writer.append(reader)

    pdf_data = {}

    # Player and event metadata
    full_name = player_info.get("full_name", "")
    pdf_data["Full Name"] = full_name
    pdf_data["Last Initial"] = player_info.get("last_initial") or get_last_initial(full_name)
    pdf_data["Konami Player ID"] = player_info.get("konami_id", "")
    pdf_data["Event Name"] = player_info.get("event_name", "")

    # Parse and set date
    date_str = player_info.get("date", "")
    month, day, year = parse_date(date_str)
    pdf_data["Month"] = month
    pdf_data["Day"] = day
    pdf_data["Year"] = year

    # Set deck total values
    pdf_data["Main Deck Total"] = str(deck["main_total"])
    pdf_data["Total Mon Cards"] = str(deck["mon_total"])
    pdf_data["Total Spell Cards"] = str(deck["spell_total"])
    pdf_data["Total Trap Cards"] = str(deck["trap_total"])
    pdf_data["Total Extra Deck"] = str(deck["extra_total"])
    pdf_data["Total Side Number"] = str(deck["side_total"])

    def fill_fields(card_list, prefix, max_slots, lowercase_first_number=False):
        """Helper to fill card names and counts into PDF fields."""
        warnings = []
        for i in range(max_slots):
            slot_num = i + 1
            name_field = f"{prefix} {slot_num} Name"
            
            # Handle template typo: Mon 1 number is lowercase
            if lowercase_first_number and slot_num == 1:
                number_field = f"{prefix} 1 number"
            else:
                number_field = f"{prefix} {slot_num} Number"

            if i < len(card_list):
                name, qty, _ = card_list[i]
                pdf_data[name_field] = name
                pdf_data[number_field] = str(qty)
            else:
                pdf_data[name_field] = ""
                pdf_data[number_field] = ""
        
        if len(card_list) > max_slots:
            excess = len(card_list) - max_slots
            warnings.append(f"Too many different cards in {prefix} section. {excess} cards were omitted from the PDF.")
        return warnings

    warnings = []

    sorted_monsters = get_sorted_list_with_names(deck["monsters"], card_db)
    sorted_spells = get_sorted_list_with_names(deck["spells"], card_db)
    sorted_traps = get_sorted_list_with_names(deck["traps"], card_db)
    sorted_extra = get_sorted_list_with_names(deck["extra"], card_db)
    sorted_side = get_sorted_list_with_names(deck["side"], card_db)

    warnings.extend(fill_fields(sorted_monsters, "Mon", 18, lowercase_first_number=True))
    warnings.extend(fill_fields(sorted_spells, "Spell", 18))
    warnings.extend(fill_fields(sorted_traps, "Trap", 18))
    warnings.extend(fill_fields(sorted_extra, "Extra", 15))
    warnings.extend(fill_fields(sorted_side, "Side", 15))

    writer.update_page_form_field_values(writer.pages[0], pdf_data)

    with open(output_path, "wb") as f:
        writer.write(f)

    return warnings
