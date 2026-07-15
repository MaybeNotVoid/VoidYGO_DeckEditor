import os

# Yu-Gi-Oh! card type bitmasks
TYPE_MONSTER = 0x1
TYPE_SPELL = 0x2
TYPE_TRAP = 0x4

def parse_ydk_file(filepath, card_db):
    """
    Parse a .ydk file and categorize cards into deck sections.
    """
    deck = {
        "monsters": {},
        "spells": {},
        "traps": {},
        "extra": {},
        "side": {},
        "main_total": 0,
        "mon_total": 0,
        "spell_total": 0,
        "trap_total": 0,
        "extra_total": 0,
        "side_total": 0
    }

    if not os.path.exists(filepath):
        return deck

    current_section = None
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line == "#main":
                current_section = "main"
            elif line == "#extra":
                current_section = "extra"
            elif line in ("!side", "#side"):
                current_section = "side"
            elif line.startswith("#") or line.startswith("!"):
                continue
            else:
                try:
                    card_id = int(line)
                    if not current_section:
                        continue
                    
                    if current_section == "main":
                        deck["main_total"] += 1
                        card_info = card_db.get(card_id, {"name": f"Unknown ({card_id})", "type": TYPE_MONSTER})
                        card_type = card_info["type"]
                        
                        if card_type & TYPE_SPELL:
                            deck["spells"][card_id] = deck["spells"].get(card_id, 0) + 1
                            deck["spell_total"] += 1
                        elif card_type & TYPE_TRAP:
                            deck["traps"][card_id] = deck["traps"].get(card_id, 0) + 1
                            deck["trap_total"] += 1
                        else:
                            deck["monsters"][card_id] = deck["monsters"].get(card_id, 0) + 1
                            deck["mon_total"] += 1
                    
                    elif current_section == "extra":
                        deck["extra"][card_id] = deck["extra"].get(card_id, 0) + 1
                        deck["extra_total"] += 1
                        
                    elif current_section == "side":
                        deck["side"][card_id] = deck["side"].get(card_id, 0) + 1
                        deck["side_total"] += 1
                except ValueError:
                    pass

    return deck

def get_sorted_list_with_names(group_dict, card_db):
    """
    Return list of tuples (name, quantity, id) sorted alphabetically by name.
    """
    list_with_names = []
    for card_id, qty in group_dict.items():
        card_info = card_db.get(card_id, {"name": f"Unknown ({card_id})", "type": 0})
        list_with_names.append((card_info["name"], qty, card_id))
    
    list_with_names.sort(key=lambda x: x[0].lower())
    return list_with_names
