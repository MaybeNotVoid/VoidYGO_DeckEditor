import os
import json
import threading
import datetime
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image, ImageTk

# Import local modules
import settings_manager
import database
import deck_parser
import pdf_exporter
import proxy_generator
import calculator

class YgoDeckApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Load default settings
        self.settings = settings_manager.load_settings()

        # Set theme and window details
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("VoidYGO Editor")
        self.geometry("1200x750")
        self.minsize(1100, 700)

        # Application state
        self.card_db = {}
        self.current_deck = None
        self.current_deck_path = ""
        self.active_tab = "decks"
        
        # State for Calculator: group_name -> {card_name: quantity_in_group}
        self.groups = {}              
        self.selected_group = None    
        
        self.create_layout()
        self.load_database_async()

    def create_layout(self):
        # Grid config: 2 columns (Sidebar & Content)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left Sidebar
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(4, weight=1)

        self.logo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="VoidYGO Editor", 
            font=ctk.CTkFont(size=20, weight="bold", family="Helvetica")
        )
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        self.sublogo_label = ctk.CTkLabel(
            self.sidebar_frame, 
            text="ProjectIgnis Edition", 
            font=ctk.CTkFont(size=12, slant="italic"),
            text_color="grey"
        )
        self.sublogo_label.grid(row=1, column=0, padx=20, pady=(0, 20))

        # Navigation buttons
        self.nav_decks_btn = ctk.CTkButton(
            self.sidebar_frame, text="Mazzi (YDK)", command=lambda: self.select_tab("decks"),
            fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
            anchor="w", font=ctk.CTkFont(size=14, weight="bold")
        )
        self.nav_decks_btn.grid(row=2, column=0, padx=20, pady=10, sticky="ew")

        self.nav_calc_btn = ctk.CTkButton(
            self.sidebar_frame, text="Calcolatore Probabilità", command=lambda: self.select_tab("calculator"),
            fg_color="transparent", text_color=("gray10", "gray90"), hover_color=("gray70", "gray30"),
            anchor="w", font=ctk.CTkFont(size=14, weight="bold")
        )
        self.nav_calc_btn.grid(row=3, column=0, padx=20, pady=10, sticky="ew")

        # Bottom appearance selector
        self.appearance_label = ctk.CTkLabel(self.sidebar_frame, text="Aspetto:", anchor="w")
        self.appearance_label.grid(row=5, column=0, padx=20, pady=(10, 0), sticky="w")
        self.appearance_option = ctk.CTkOptionMenu(
            self.sidebar_frame, values=["Dark", "Light", "System"], command=self.change_appearance_mode
        )
        self.appearance_option.grid(row=6, column=0, padx=20, pady=(5, 20), sticky="ew")
        self.appearance_option.set("Dark")

        # Main content area
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.grid(row=0, column=1, sticky="nsew", padx=15, pady=15)
        self.content_frame.grid_columnconfigure(0, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Setup tab frames
        self.decks_tab_frame = self.create_decks_tab()
        self.calculator_tab_frame = self.create_calculator_tab()

        self.select_tab("decks")

        self.status_bar = ctk.CTkLabel(self, text="Loading...", anchor="w", fg_color="transparent", text_color="grey")
        self.status_bar.grid(row=1, column=0, columnspan=2, padx=15, pady=(0, 5), sticky="ew")

    def select_tab(self, tab_name):
        self.active_tab = tab_name
        self.decks_tab_frame.grid_remove()
        self.calculator_tab_frame.grid_remove()

        self.nav_decks_btn.configure(fg_color="transparent")
        self.nav_calc_btn.configure(fg_color="transparent")
        
        if tab_name == "decks":
            self.decks_tab_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_decks_btn.configure(fg_color=("gray75", "gray25"))
        elif tab_name == "calculator":
            self.calculator_tab_frame.grid(row=0, column=0, sticky="nsew")
            self.nav_calc_btn.configure(fg_color=("gray75", "gray25"))
            self.refresh_calculator_card_list()

    def change_appearance_mode(self, new_mode):
        ctk.set_appearance_mode(new_mode.lower())

    def update_status(self, text):
        self.status_bar.configure(text=text)

    # Load EDOPro database asynchronously
    def load_database_async(self):
        self.update_status("Loading card database...")
        threading.Thread(target=self.load_database_thread, daemon=True).start()

    def load_database_thread(self):
        ignis_path = self.settings.get("project_ignis_path", r"C:\ProjectIgnis")
        try:
            db_cards = database.load_card_database(ignis_path)
            self.card_db = db_cards
            count = len(db_cards)
            self.update_status(f"Card database loaded successfully. Found {count} cards.")
            self.after(0, self.refresh_deck_list)
        except Exception as e:
            self.update_status(f"Error loading database: {e}")
            self.after(0, lambda: messagebox.showerror("Database Error", f"Could not load card database:\n{e}"))

    # -------------------------------------------------------------
    # DECKS TAB UI AND LOGIC
    # -------------------------------------------------------------
    def create_decks_tab(self):
        frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=1)  # Left: Mazzi List
        frame.grid_columnconfigure(1, weight=2)  # Middle: Card List
        frame.grid_columnconfigure(2, weight=2)  # Right: Config panel & Preview
        frame.grid_rowconfigure(0, weight=1)

        # LEFT FRAME: Mazzi List
        left_frame = ctk.CTkFrame(frame)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)

        lbl_decks = ctk.CTkLabel(left_frame, text="Mazzi Disponibili", font=ctk.CTkFont(weight="bold"))
        lbl_decks.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        self.decks_scroll_frame = ctk.CTkScrollableFrame(left_frame)
        self.decks_scroll_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

        btn_layout = ctk.CTkFrame(left_frame, fg_color="transparent")
        btn_layout.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        btn_layout.grid_columnconfigure(0, weight=1)
        btn_layout.grid_columnconfigure(1, weight=1)

        btn_refresh = ctk.CTkButton(btn_layout, text="Aggiorna", command=self.refresh_deck_list)
        btn_refresh.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        btn_browse = ctk.CTkButton(btn_layout, text="Sfoglia...", command=self.browse_ydk)
        btn_browse.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # MIDDLE FRAME: Card List with wrappable title
        middle_frame = ctk.CTkFrame(frame)
        middle_frame.grid(row=0, column=1, sticky="nsew", padx=5)
        middle_frame.grid_rowconfigure(1, weight=1)
        middle_frame.grid_columnconfigure(0, weight=1)

        self.deck_title_lbl = ctk.CTkLabel(
            middle_frame, 
            text="Nessun mazzo caricato", 
            font=ctk.CTkFont(size=14, weight="bold"),
            wraplength=320,
            justify="left",
            anchor="w"
        )
        self.deck_title_lbl.grid(row=0, column=0, padx=10, pady=10, sticky="ew")

        self.cards_scroll_frame = ctk.CTkScrollableFrame(middle_frame)
        self.cards_scroll_frame.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

        # RIGHT FRAME: Config panel & Preview (Settings integrated)
        right_frame = ctk.CTkFrame(frame)
        right_frame.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        right_frame.grid_rowconfigure(1, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)

        # Image Preview
        preview_frame = ctk.CTkFrame(right_frame, height=220, fg_color="transparent")
        preview_frame.grid(row=0, column=0, padx=10, pady=5, sticky="ew")
        preview_frame.grid_columnconfigure(0, weight=1)
        
        self.card_img_lbl = ctk.CTkLabel(preview_frame, text="Seleziona una carta\nper vedere l'anteprima", width=150, height=218, fg_color="gray25", corner_radius=8)
        self.card_img_lbl.grid(row=0, column=0, pady=5)

        # Form Scrollable frame for settings and player data
        form_scroll = ctk.CTkScrollableFrame(right_frame)
        form_scroll.grid(row=1, column=0, padx=10, pady=5, sticky="nsew")
        form_scroll.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form_scroll, text="Nome Completo:").grid(row=0, column=0, padx=10, pady=6, sticky="w")
        self.entry_name = ctk.CTkEntry(form_scroll)
        self.entry_name.grid(row=0, column=1, padx=10, pady=6, sticky="ew")
        self.entry_name.bind("<KeyRelease>", self.on_name_changed)

        ctk.CTkLabel(form_scroll, text="Iniziale Cognome:").grid(row=1, column=0, padx=10, pady=6, sticky="w")
        self.entry_initial = ctk.CTkEntry(form_scroll)
        self.entry_initial.grid(row=1, column=1, padx=10, pady=6, sticky="ew")

        ctk.CTkLabel(form_scroll, text="ID Konami Player:").grid(row=2, column=0, padx=10, pady=6, sticky="w")
        self.entry_konami = ctk.CTkEntry(form_scroll, placeholder_text="Non obbligatorio")
        self.entry_konami.grid(row=2, column=1, padx=10, pady=6, sticky="ew")

        ctk.CTkLabel(form_scroll, text="Nome Evento:").grid(row=3, column=0, padx=10, pady=6, sticky="w")
        self.entry_event = ctk.CTkEntry(form_scroll)
        self.entry_event.grid(row=3, column=1, padx=10, pady=6, sticky="ew")

        ctk.CTkLabel(form_scroll, text="Data:").grid(row=4, column=0, padx=10, pady=6, sticky="w")
        self.entry_date = ctk.CTkEntry(form_scroll)
        self.entry_date.grid(row=4, column=1, padx=10, pady=6, sticky="ew")

        ctk.CTkLabel(form_scroll, text="Ignis Path:").grid(row=5, column=0, padx=10, pady=6, sticky="w")
        self.entry_path_frame = ctk.CTkFrame(form_scroll, fg_color="transparent")
        self.entry_path_frame.grid(row=5, column=1, padx=10, pady=6, sticky="ew")
        self.entry_path_frame.grid_columnconfigure(0, weight=1)

        self.entry_path = ctk.CTkEntry(self.entry_path_frame)
        self.entry_path.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        btn_browse_path = ctk.CTkButton(self.entry_path_frame, text="...", width=30, command=self.browse_ignis_path)
        btn_browse_path.grid(row=0, column=1)

        # Save as Default settings button
        btn_save_defaults = ctk.CTkButton(form_scroll, text="Salva come Predefiniti", fg_color="gray30", hover_color="gray40", command=self.save_user_settings_direct)
        btn_save_defaults.grid(row=6, column=0, columnspan=2, padx=10, pady=12, sticky="ew")
        
        self.reset_form_defaults()

        # Action Buttons
        actions_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        actions_frame.grid(row=2, column=0, padx=10, pady=10, sticky="ew")
        actions_frame.grid_columnconfigure(0, weight=1)
        actions_frame.grid_columnconfigure(1, weight=1)

        self.btn_export_pdf = ctk.CTkButton(actions_frame, text="Esporta PDF Torneo", command=self.export_tournament_pdf, state="disabled")
        self.btn_export_pdf.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="ew")

        self.btn_export_proxies = ctk.CTkButton(actions_frame, text="Stampa Proxy (PDF)", fg_color="#2b8a3e", hover_color="#237032", command=self.export_proxies_pdf, state="disabled")
        self.btn_export_proxies.grid(row=0, column=1, padx=(5, 0), pady=5, sticky="ew")

        return frame

    def reset_form_defaults(self):
        self.entry_name.delete(0, tk.END)
        self.entry_name.insert(0, self.settings.get("full_name", ""))
        
        self.entry_konami.delete(0, tk.END)
        self.entry_konami.insert(0, self.settings.get("konami_id", ""))
        
        self.entry_event.delete(0, tk.END)
        self.entry_event.insert(0, self.settings.get("event_name", ""))

        self.entry_date.delete(0, tk.END)
        self.entry_date.insert(0, datetime.date.today().strftime("%d/%m/%Y"))

        self.entry_path.delete(0, tk.END)
        self.entry_path.insert(0, self.settings.get("project_ignis_path", r"C:\ProjectIgnis"))

        initial = pdf_exporter.get_last_initial(self.settings.get("full_name", ""))
        self.entry_initial.delete(0, tk.END)
        self.entry_initial.insert(0, initial)

    def on_name_changed(self, event):
        full_name = self.entry_name.get()
        initial = pdf_exporter.get_last_initial(full_name)
        self.entry_initial.delete(0, tk.END)
        self.entry_initial.insert(0, initial)

    def browse_ignis_path(self):
        path = filedialog.askdirectory(initialdir=self.entry_path.get())
        if path:
            self.entry_path.delete(0, tk.END)
            self.entry_path.insert(0, path)

    def save_user_settings_direct(self):
        # Save values directly from form fields as defaults
        self.settings["full_name"] = self.entry_name.get().strip()
        self.settings["konami_id"] = self.entry_konami.get().strip()
        self.settings["event_name"] = self.entry_event.get().strip()
        
        new_path = self.entry_path.get().strip()
        path_changed = (new_path != self.settings.get("project_ignis_path"))
        self.settings["project_ignis_path"] = new_path

        success = settings_manager.save_settings(self.settings)
        if success:
            messagebox.showinfo("Successo", "Impostazioni predefinite salvate correttamente!")
            if path_changed:
                self.load_database_async()
            else:
                self.refresh_deck_list()
        else:
            messagebox.showerror("Errore", "Impossibile salvare le impostazioni.")

    def refresh_deck_list(self):
        for widget in self.decks_scroll_frame.winfo_children():
            widget.destroy()

        ignis_path = self.settings.get("project_ignis_path", r"C:\ProjectIgnis")
        deck_dir = os.path.join(ignis_path, "deck")
        
        if not os.path.isdir(deck_dir):
            lbl = ctk.CTkLabel(self.decks_scroll_frame, text="Mazzi folder not found.\nCheck Ignis path.", text_color="red")
            lbl.pack(pady=20)
            return

        ydk_files = glob_ydk_files(deck_dir)
        if not ydk_files:
            lbl = ctk.CTkLabel(self.decks_scroll_frame, text="No .ydk files found.")
            lbl.pack(pady=20)
            return

        for path in ydk_files:
            filename = os.path.basename(path)
            btn = ctk.CTkButton(
                self.decks_scroll_frame, 
                text=filename.replace(".ydk", ""), 
                anchor="w",
                fg_color="transparent", 
                text_color=("gray10", "gray90"), 
                hover_color=("gray70", "gray30"),
                command=lambda p=path: self.load_ydk(p)
            )
            btn.pack(fill="x", pady=2)

    def browse_ydk(self):
        path = filedialog.askopenfilename(filetypes=[("YGOPro Deck", "*.ydk")])
        if path:
            self.load_ydk(path)

    def load_ydk(self, filepath):
        self.current_deck_path = filepath
        self.update_status(f"Loading deck: {os.path.basename(filepath)}...")
        
        try:
            self.current_deck = deck_parser.parse_ydk_file(filepath, self.card_db)
            deck_name = os.path.basename(filepath).replace(".ydk", "")
            
            stats_text = (
                f"{deck_name}\n"
                f"Main: {self.current_deck['main_total']} (Monsters: {self.current_deck['mon_total']} | "
                f"Spells: {self.current_deck['spell_total']} | Traps: {self.current_deck['trap_total']})\n"
                f"Extra: {self.current_deck['extra_total']} | Side: {self.current_deck['side_total']}"
            )
            self.deck_title_lbl.configure(text=stats_text)
            
            self.btn_export_pdf.configure(state="normal")
            self.btn_export_proxies.configure(state="normal")
            
            self.populate_card_list()
            self.update_status(f"Deck '{deck_name}' loaded.")
            
            # Reset calculator groups
            self.groups = {}
            self.selected_group = None
            self.refresh_calculator_card_list()
            self.refresh_calculator_groups()
            self.refresh_calculator_probabilities()
        except Exception as e:
            self.update_status(f"Error loading deck: {e}")
            messagebox.showerror("Deck Error", f"Could not load deck:\n{e}")

    def populate_card_list(self):
        for widget in self.cards_scroll_frame.winfo_children():
            widget.destroy()

        if not self.current_deck:
            return

        db = self.card_db

        def add_header(title):
            lbl = ctk.CTkLabel(self.cards_scroll_frame, text=title, font=ctk.CTkFont(weight="bold", size=13), text_color="#D4AF37")
            lbl.pack(anchor="w", pady=(10, 2), padx=5)

        def add_cards(card_dict, section_name):
            sorted_cards = deck_parser.get_sorted_list_with_names(card_dict, db)
            if not sorted_cards:
                lbl = ctk.CTkLabel(self.cards_scroll_frame, text="  Empty", text_color="grey")
                lbl.pack(anchor="w", padx=15)
                return
            
            for name, qty, card_id in sorted_cards:
                card_lbl = ctk.CTkButton(
                    self.cards_scroll_frame,
                    text=f"{qty}x  {name}",
                    anchor="w",
                    fg_color="transparent",
                    text_color=("gray10", "gray90"),
                    hover_color=("gray70", "gray30"),
                    height=24,
                    command=lambda cid=card_id: self.show_card_preview(cid)
                )
                card_lbl.pack(fill="x", padx=10, pady=1)

        add_header(f"MAIN DECK ({self.current_deck['main_total']})")
        add_cards(self.current_deck["monsters"], "Mostri")
        add_cards(self.current_deck["spells"], "Magie")
        add_cards(self.current_deck["traps"], "Trappole")
        
        add_header(f"EXTRA DECK ({self.current_deck['extra_total']})")
        add_cards(self.current_deck["extra"], "Extra")
        
        add_header(f"SIDE DECK ({self.current_deck['side_total']})")
        add_cards(self.current_deck["side"], "Side")

    def show_card_preview(self, card_id):
        ignis_path = self.settings.get("project_ignis_path", r"C:\ProjectIgnis")
        local_pic = os.path.join(ignis_path, "pics", f"{card_id}.jpg")
        
        if os.path.exists(local_pic):
            self.display_card_image(local_pic)
        else:
            self.card_img_lbl.configure(text="Downloading...")
            threading.Thread(target=self.download_preview_thread, args=(card_id, local_pic), daemon=True).start()

    def download_preview_thread(self, card_id, save_path):
        url = f"https://images.ygoprodeck.com/images/cards/{card_id}.jpg"
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                os.makedirs(os.path.dirname(save_path), exist_ok=True)
                with open(save_path, "wb") as f:
                    f.write(response.content)
                self.after(0, lambda: self.display_card_image(save_path))
            else:
                self.after(0, lambda: self.card_img_lbl.configure(text=f"No image available\n({card_id})"))
        except Exception:
            self.after(0, lambda: self.card_img_lbl.configure(text="Download failed"))

    def display_card_image(self, img_path):
        try:
            img = Image.open(img_path)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(150, 218))
            self.card_img_lbl.configure(image=ctk_img, text="")
            self.card_img_lbl.image = ctk_img
        except Exception as e:
            self.card_img_lbl.configure(text=f"Load error:\n{e}")

    def export_tournament_pdf(self):
        if not self.current_deck:
            return

        player_info = {
            "full_name": self.entry_name.get().strip(),
            "last_initial": self.entry_initial.get().strip(),
            "konami_id": self.entry_konami.get().strip(),
            "event_name": self.entry_event.get().strip(),
            "date": self.entry_date.get().strip()
        }

        if not player_info["full_name"]:
            messagebox.showwarning("Dati Mancanti", "Il campo 'Nome Completo' è obbligatorio.")
            return

        default_filename = f"Decklist_{os.path.basename(self.current_deck_path).replace('.ydk', '')}.pdf"
        output_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
            initialfile=default_filename
        )
        
        if not output_path:
            return

        self.update_status("Compiling PDF Decklist...")
        try:
            warnings = pdf_exporter.export_deck_to_pdf(
                self.current_deck, self.card_db, player_info, output_path
            )
            self.update_status(f"Decklist saved to: {output_path}")
            
            if warnings:
                msg = "PDF generated with some warnings:\n\n" + "\n".join(warnings)
                messagebox.showwarning("Export Warning", msg)
            else:
                messagebox.showinfo("Successo", "Esportazione della Decklist completata!")
        except Exception as e:
            self.update_status(f"PDF export failed: {e}")
            messagebox.showerror("Export Error", f"Could not fill PDF form:\n{e}")

    def export_proxies_pdf(self):
        if not self.current_deck:
            return

        default_filename = f"Proxy_{os.path.basename(self.current_deck_path).replace('.ydk', '')}.pdf"
        output_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Document", "*.pdf")],
            initialfile=default_filename
        )
        
        if not output_path:
            return

        progress_win = ctk.CTkToplevel(self)
        progress_win.title("Generazione Proxy HD")
        progress_win.geometry("380x160")
        progress_win.resizable(False, False)
        progress_win.grab_set()
        progress_win.lift()
        progress_win.attributes("-topmost", True)

        lbl = ctk.CTkLabel(progress_win, text="Preparazione e download immagini HD...", pady=10)
        lbl.pack()

        pbar = ctk.CTkProgressBar(progress_win, width=300)
        pbar.pack(pady=10)
        pbar.set(0)

        # Allow canceling/closing
        btn_close = ctk.CTkButton(progress_win, text="Chiudi", command=progress_win.destroy)
        btn_close.pack(pady=5)

        def run_generation():
            ignis_path = self.settings.get("project_ignis_path", r"C:\ProjectIgnis")
            
            def update_progress(curr, total):
                progress = curr / total
                self.after(0, lambda: pbar.set(progress))
                self.after(0, lambda: lbl.configure(text=f"Processando carta HD {curr} di {total}..."))

            try:
                self.update_status("Generating proxy PDF sheets...")
                proxy_generator.generate_proxy_pdf(
                    self.current_deck, self.card_db, ignis_path, output_path, update_progress
                )
                self.update_status("Proxy generation completed.")
                self.after(0, progress_win.destroy)
                self.after(0, lambda: messagebox.showinfo("Successo", "Fogli proxy HD generati con successo!"))
            except Exception as e:
                self.update_status(f"Proxy generation failed: {e}")
                self.after(0, progress_win.destroy)
                self.after(0, lambda: messagebox.showerror("Export Error", f"Could not generate proxies:\n{e}"))

        threading.Thread(target=run_generation, daemon=True).start()

    # -------------------------------------------------------------
    # CALCULATOR TAB UI AND LOGIC (REAL-TIME REACTIVE GROUP CALC)
    # -------------------------------------------------------------
    def create_calculator_tab(self):
        frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        frame.grid_columnconfigure(0, weight=2)  # Left: Main Deck Cards selector
        frame.grid_columnconfigure(1, weight=3)  # Middle: Groups manager
        frame.grid_columnconfigure(2, weight=3)  # Right: Probability display board
        frame.grid_rowconfigure(0, weight=1)

        # LEFT FRAME: Card Selector with exact copy selectors
        left_frame = ctk.CTkFrame(frame)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left_frame, text="Carte nel Main Deck", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=10, pady=10, sticky="w")
        
        self.calc_deck_scroll = ctk.CTkScrollableFrame(left_frame)
        self.calc_deck_scroll.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

        # MIDDLE FRAME: Group Manager
        middle_frame = ctk.CTkFrame(frame)
        middle_frame.grid(row=0, column=1, sticky="nsew", padx=5)
        middle_frame.grid_rowconfigure(2, weight=1)
        middle_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(middle_frame, text="Gruppi di Carte", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=10, pady=10, sticky="w")

        group_form = ctk.CTkFrame(middle_frame, fg_color="transparent")
        group_form.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        group_form.grid_columnconfigure(0, weight=1)

        self.entry_group_name = ctk.CTkEntry(group_form, placeholder_text="Es: Starters, Handtraps")
        self.entry_group_name.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        
        btn_add_group = ctk.CTkButton(group_form, text="Crea Gruppo", width=100, command=self.add_card_group)
        btn_add_group.grid(row=0, column=1, padx=(5, 0))

        self.groups_scroll = ctk.CTkScrollableFrame(middle_frame)
        self.groups_scroll.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="nsew")

        # RIGHT FRAME: Probability Board
        right_frame = ctk.CTkFrame(frame)
        right_frame.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        right_frame.grid_rowconfigure(1, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right_frame, text="Probabilità di Pescata", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, padx=10, pady=10, sticky="w")

        self.probabilities_scroll = ctk.CTkScrollableFrame(right_frame)
        self.probabilities_scroll.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")

        return frame

    def refresh_calculator_card_list(self):
        # Clear left cards list
        for widget in self.calc_deck_scroll.winfo_children():
            widget.destroy()

        if not self.current_deck:
            lbl = ctk.CTkLabel(self.calc_deck_scroll, text="Carica un mazzo per iniziare", text_color="grey")
            lbl.pack(pady=20)
            return

        db = self.card_db
        main_cards_counts = {}

        # Count frequencies in Main Deck (monsters, spells, traps)
        def count_section(section):
            for cid, qty in section.items():
                name = db.get(cid, {}).get("name", f"Unknown ({cid})")
                main_cards_counts[name] = main_cards_counts.get(name, 0) + qty

        count_section(self.current_deck["monsters"])
        count_section(self.current_deck["spells"])
        count_section(self.current_deck["traps"])

        sorted_names = sorted(list(main_cards_counts.keys()))
        
        self.card_qty_selectors = {}
        group_data = self.groups.get(self.selected_group, {}) if self.selected_group else {}

        for name in sorted_names:
            max_qty = main_cards_counts[name]
            
            # Row frame for card name and its quantity dropdown
            row_frame = ctk.CTkFrame(self.calc_deck_scroll, fg_color="transparent")
            row_frame.pack(fill="x", pady=2, padx=5)
            row_frame.grid_columnconfigure(0, weight=1)
            
            # Display name and total copies in deck
            lbl_card = ctk.CTkLabel(row_frame, text=f"{name} ({max_qty}x)", font=ctk.CTkFont(size=12), anchor="w", wraplength=210, justify="left")
            lbl_card.grid(row=0, column=0, sticky="w")
            
            # Dropdown menu to choose copy counts
            values = [str(i) for i in range(max_qty + 1)]
            opt = ctk.CTkOptionMenu(
                row_frame, 
                values=values, 
                width=65, 
                height=22,
                command=lambda val, n=name: self.on_card_qty_changed(n, int(val))
            )
            opt.grid(row=0, column=1, padx=(5, 0))
            
            if not self.selected_group:
                opt.configure(state="disabled")
            
            # Restore selection
            current_val = group_data.get(name, 0)
            if current_val > max_qty:
                current_val = max_qty
            opt.set(str(current_val))
            
            self.card_qty_selectors[name] = opt

    def on_card_qty_changed(self, card_name, value):
        if not self.selected_group:
            return

        group_dict = self.groups[self.selected_group]
        if value == 0:
            if card_name in group_dict:
                del group_dict[card_name]
        else:
            group_dict[card_name] = value

        self.refresh_calculator_groups_light()
        self.refresh_calculator_probabilities()

    def add_card_group(self):
        name = self.entry_group_name.get().strip()
        if not name:
            return
        if not self.current_deck:
            messagebox.showwarning("Errore", "Carica un mazzo prima di creare dei gruppi.")
            return
        if name in self.groups:
            messagebox.showwarning("Duplicato", f"Il gruppo '{name}' esiste già.")
            return

        self.groups[name] = {}
        self.selected_group = name
        
        self.entry_group_name.delete(0, tk.END)
        self.refresh_calculator_card_list()
        self.refresh_calculator_groups()
        self.refresh_calculator_probabilities()
        self.update_status(f"Gruppo '{name}' creato. Imposta le quantità a sinistra.")

    def select_card_group(self, name):
        self.selected_group = name
        self.refresh_calculator_groups()
        self.refresh_calculator_card_list()

    def delete_card_group(self, name):
        if name in self.groups:
            del self.groups[name]
            if self.selected_group == name:
                self.selected_group = None
            self.refresh_calculator_groups()
            self.refresh_calculator_card_list()
            self.refresh_calculator_probabilities()
            self.update_status(f"Gruppo '{name}' rimosso.")

    def refresh_calculator_groups(self):
        for widget in self.groups_scroll.winfo_children():
            widget.destroy()

        if not self.groups:
            lbl = ctk.CTkLabel(self.groups_scroll, text="Nessun gruppo definito", text_color="grey")
            lbl.pack(pady=20)
            return

        for gname in sorted(self.groups.keys()):
            card_dict = self.groups[gname]
            
            is_selected = (gname == self.selected_group)
            bg_color = ("gray80", "gray20") if is_selected else "transparent"
            border_width = 1 if is_selected else 0
            border_color = "#D4AF37" if is_selected else None

            g_frame = ctk.CTkFrame(self.groups_scroll, fg_color=bg_color, border_width=border_width, border_color=border_color)
            g_frame.pack(fill="x", pady=4, padx=2)
            g_frame.grid_columnconfigure(0, weight=1)

            total_copies = sum(card_dict.values())
            lbl_name = ctk.CTkLabel(g_frame, text=f"{gname} ({total_copies} copie)", font=ctk.CTkFont(weight="bold"))
            lbl_name.grid(row=0, column=0, padx=10, pady=5, sticky="w")
            
            lbl_name.bind("<Button-1>", lambda e, n=gname: self.select_card_group(n))
            g_frame.bind("<Button-1>", lambda e, n=gname: self.select_card_group(n))

            btn_del = ctk.CTkButton(g_frame, text="Elimina", width=60, fg_color="#c92a2a", hover_color="#a61d1d", command=lambda n=gname: self.delete_card_group(n))
            btn_del.grid(row=0, column=1, padx=10, pady=5)

            # Details
            details_list = [f"{n} ({q}x)" for n, q in sorted(card_dict.items())]
            details = ", ".join(details_list) if details_list else "Usa i selettori a sinistra..."
            lbl_details = ctk.CTkLabel(g_frame, text=details, font=ctk.CTkFont(size=10, slant="italic"), text_color="grey", wraplength=230, justify="left")
            lbl_details.grid(row=1, column=0, columnspan=2, padx=10, pady=(0, 5), sticky="w")
            lbl_details.bind("<Button-1>", lambda e, n=gname: self.select_card_group(n))

    def refresh_calculator_groups_light(self):
        self.refresh_calculator_groups()

    def refresh_calculator_probabilities(self):
        """
        Recalculate draw probability of card groups.
        """
        for widget in self.probabilities_scroll.winfo_children():
            widget.destroy()

        if not self.current_deck:
            lbl = ctk.CTkLabel(self.probabilities_scroll, text="Carica un mazzo per visualizzare", text_color="grey")
            lbl.pack(pady=20)
            return

        if not self.groups:
            lbl = ctk.CTkLabel(self.probabilities_scroll, text="Crea un gruppo per vedere le probabilità", text_color="grey")
            lbl.pack(pady=20)
            return

        db = self.card_db
        main_cards = []
        
        def add_main_group(group_dict):
            for card_id, qty in group_dict.items():
                name = db.get(card_id, {}).get("name", f"Unknown ({card_id})")
                for _ in range(qty):
                    main_cards.append(name)

        add_main_group(self.current_deck["monsters"])
        add_main_group(self.current_deck["spells"])
        add_main_group(self.current_deck["traps"])

        deck_size = len(main_cards)
        if deck_size == 0:
            return

        for gname in sorted(self.groups.keys()):
            group_dict = self.groups[gname]
            
            # Count copies belonging to the group in this deck
            group_size_in_deck = calculator.get_deck_group_counts(main_cards, group_dict)

            stats_5 = calculator.calculate_single_group_stats(deck_size, group_size_in_deck, 5)
            stats_6 = calculator.calculate_single_group_stats(deck_size, group_size_in_deck, 6)

            p_frame = ctk.CTkFrame(self.probabilities_scroll)
            p_frame.pack(fill="x", pady=6, padx=2)
            
            lbl_title = ctk.CTkLabel(p_frame, text=f"Gruppo: {gname}", font=ctk.CTkFont(size=14, weight="bold", family="Helvetica"), text_color="#D4AF37")
            lbl_title.pack(anchor="w", padx=10, pady=(5, 2))
            
            lbl_count = ctk.CTkLabel(p_frame, text=f"Copie inserite nel gruppo: {group_size_in_deck} / {deck_size} carte", font=ctk.CTkFont(size=11, slant="italic"), text_color="grey")
            lbl_count.pack(anchor="w", padx=10, pady=(0, 10))

            cols_frame = ctk.CTkFrame(p_frame, fg_color="transparent")
            cols_frame.pack(fill="x", padx=10, pady=(0, 8))
            cols_frame.grid_columnconfigure(0, weight=1)
            cols_frame.grid_columnconfigure(1, weight=1)

            # Going 1st (5 cards)
            col1 = ctk.CTkFrame(cols_frame, fg_color=("gray90", "gray20"))
            col1.grid(row=0, column=0, padx=(0, 5), sticky="nsew")
            ctk.CTkLabel(col1, text="Primo (5 carte)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#51cf66").pack(pady=2)
            
            txt5 = (
                f"Almeno 1 (\u22651): {stats_5['at_least_1']*100:.2f}%\n"
                f"Almeno 2 (\u22652): {stats_5['at_least_2']*100:.2f}%\n"
                f"Nessuno (==0): {stats_5['exactly_0']*100:.2f}%"
            )
            ctk.CTkLabel(col1, text=txt5, font=ctk.CTkFont(size=11), justify="left").pack(padx=5, pady=(2, 5))

            # Going 2nd (6 cards)
            col2 = ctk.CTkFrame(cols_frame, fg_color=("gray90", "gray20"))
            col2.grid(row=0, column=1, padx=(5, 0), sticky="nsew")
            ctk.CTkLabel(col2, text="Secondo (6 carte)", font=ctk.CTkFont(size=11, weight="bold"), text_color="#ff922b").pack(pady=2)
            
            txt6 = (
                f"Almeno 1 (\u22651): {stats_6['at_least_1']*100:.2f}%\n"
                f"Almeno 2 (\u22652): {stats_6['at_least_2']*100:.2f}%\n"
                f"Nessuno (==0): {stats_6['exactly_0']*100:.2f}%"
            )
            ctk.CTkLabel(col2, text=txt6, font=ctk.CTkFont(size=11), justify="left").pack(padx=5, pady=(2, 5))

# Helper to load .ydk files
def glob_ydk_files(directory):
    files = []
    if os.path.exists(directory):
        for f in os.listdir(directory):
            if f.endswith(".ydk"):
                files.append(os.path.join(directory, f))
    return sorted(files)

if __name__ == "__main__":
    app = YgoDeckApp()
    app.mainloop()
