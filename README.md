# VoidYGO Editor

VoidYGO Editor is a modern, dark-themed Yu-Gi-Oh! Deck Manager and Draw Probability Calculator built specifically for EDOPro / ProjectIgnis. 

It streamlines the workflow of tournament players, allowing them to manage their decks, compile official registration forms, print high-definition proxies, and calculate draw stats in a single desktop application.

---

## Features

- **Decklist PDF Compiler**: Automatically fills out the official Yu-Gi-Oh! TCG Constructed Decklist PDF (`YGO_Constructed_Decklist_EN.pdf` located on your Desktop) with your player details and alphabetized card counts.
- **HD Proxy Generator**: Layouts card proxies in a 3x3 grid on A4 sheets (exact card dimensions: `59 x 86 mm`) with thin cutting guides.
- **Asynchronous HD Downloader & Cache**: Fetches high-definition card art from YGOPRODeck CDN, saving it to EDOPro's `pics` directory. It uses a local cache (`hd_cache.json`) to speed up subsequent exports and falls back gracefully to standard local artwork on a per-card basis if offline or for custom cards.
- **Real-Time Group-Based Calculator**: Provides instantaneous draw probabilities for Going 1st (5-card hands) and Going 2nd (6-card hands) using exact hypergeometric distribution. Supports defining card counts (1x, 2x, 3x) per card.
- **Consolidated UI**: All settings (player name, Konami ID, event, and EDOPro directory path) are integrated directly into the right panel of the Decks view for instant updates.

---

## Installation & Setup

### Prerequisites
- Python 3.8 or higher.
- A local installation of EDOPro (ProjectIgnis).
- The official PDF registration template placed on your Desktop: `C:\Users\<username>\Desktop\YGO_Constructed_Decklist_EN.pdf`.

### Installation Steps
1. Clone this repository or download the source code:
   ```bash
   git clone https://github.com/MaybeNotVoid/VoidYGO_DeckEditor.git
   cd VoidYGO_DeckEditor
   ```
2. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python main.py
   ```
4. **Configure your paths**: Once the GUI opens, set the directory of your EDOPro installation (e.g. `C:\ProjectIgnis`) in the **Ignis Path** setting on the right side of the window, and click **Salva come Predefiniti**. The app will automatically scan and load the card database.

---

## Credits & Acknowledgments

- Special thanks to the [ProjectIgnis Team](https://github.com/ProjectIgnis) for EDOPro, the card databases (`.cdb` formats), and their dedication to the Yu-Gi-Oh! community.
- Grateful thanks to [NiiMiyo](https://github.com/NiiMiyo/EDOPro-Hd-Downloader) for the EDOPro HD Downloader project, which provided inspiration and logic for retrieving high-resolution card artwork from YGOPRODeck.
- Card artwork and CDN resources are powered by [YGOPRODeck](https://ygoprodeck.com/).
