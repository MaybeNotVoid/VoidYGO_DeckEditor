import os
import glob
import sqlite3

def load_card_database(project_ignis_path):
    """
    Search project directory for .cdb SQLite files and load card names and types.
    """
    cards = {}
    if not project_ignis_path or not os.path.isdir(project_ignis_path):
        return cards

    # Locate database files recursively in subdirectories
    cdb_paths = [
        os.path.join(project_ignis_path, "expansions", "**", "*.cdb"),
        os.path.join(project_ignis_path, "repositories", "**", "*.cdb"),
        os.path.join(project_ignis_path, "*.cdb")
    ]
    
    cdb_files = []
    for pattern in cdb_paths:
        cdb_files.extend(glob.glob(pattern, recursive=True))
    
    cdb_files = list(set(os.path.abspath(f) for f in cdb_files))
    
    # Sort files to ensure standard databases are processed first
    cdb_files.sort(key=lambda x: ("cards.cdb" in x, "delta" in x, x))

    for f in cdb_files:
        # Exclude Rush Duel databases
        if "cards-rush" in os.path.basename(f).lower() or "prerelease-cards-rush" in os.path.basename(f).lower():
            continue
        try:
            conn = sqlite3.connect(f)
            cur = conn.cursor()
            cur.execute("""
                SELECT t.id, t.name, d.type 
                FROM texts t 
                JOIN datas d ON t.id = d.id
            """)
            rows = cur.fetchall()
            for card_id, name, card_type in rows:
                cards[card_id] = {
                    "name": name,
                    "type": card_type
                }
            conn.close()
        except sqlite3.Error:
            pass
        except Exception:
            pass

    return cards
