import customtkinter as ctk
import mpv
import threading
import time
from pyradios import RadioBrowser
import requests
import json
import tkinter as tk
import webbrowser
import random

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

class RadioApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Radio PL 📻")
        self.geometry("1100x700")
        self.resizable(False, False)
        try:
            self.iconphoto(False, tk.PhotoImage(file='icon.png'))
        except:
            pass  # Jeśli plik nie istnieje, pomiń

        self.current_station = None
        self.is_playing = False
        self.volume = 70  # mpv używa 0-100
        self.player = None
        data = self.load_data()
        if isinstance(data, list):
            self.favorites = data
            self.queue = []
        else:
            self.favorites = data.get('favorites', [])
            self.queue = data.get('queue', [])
        self._migrate_data()
        self.current_stations = []
        self.queue = []
        self.current_index = -1
        self.stream_check_timer = None
        self.is_playing_view = False

        self.create_ui()

    def load_data(self):
        try:
            with open('ulubione.json', 'r') as f:
                return json.load(f)
        except:
            return {'favorites': [], 'queue': []}

    def save_data(self):
        with open('ulubione.json', 'w') as f:
            json.dump({'favorites': self.favorites, 'queue': self.queue}, f)

    def _migrate_data(self):
        for station in self.favorites:
            if 'urls' not in station:
                station['urls'] = [station.get('url', '')]
        for station in self.queue:
            if 'urls' not in station:
                station['urls'] = [station.get('url', '')]
        self.save_data()

    def toggle_theme(self):
        if self.theme_switch.get():
            ctk.set_appearance_mode("dark")
        else:
            ctk.set_appearance_mode("light")

    def create_ui(self):
        # Layout: sidebar | main content
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        # Sidebar (lewa kolumna)
        sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(sidebar, text="Radio PL", font=("Helvetica", 28, "bold")).pack(pady=30)

        self.search_entry = ctk.CTkEntry(sidebar, placeholder_text="Szukaj stacji (RMF, Eska, rock, pop...)", width=240)
        self.search_entry.pack(pady=10)
        self.search_entry.bind("<Return>", lambda e: self.search_stations())

        search_btn = ctk.CTkButton(sidebar, text="Szukaj", command=self.search_stations, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870")
        search_btn.pack(pady=5)

        self.station_list = ctk.CTkScrollableFrame(sidebar, width=260, height=400)
        self.station_list.pack(pady=20, fill="both", expand=True)

        # Sekcja ulubionych
        self.favorites_label = ctk.CTkLabel(sidebar, text="❤️ Ulubione", font=("Helvetica", 20, "bold"))
        self.favorites_label.pack(pady=10)

        self.favorites_list = ctk.CTkScrollableFrame(sidebar, width=260, height=200)
        self.favorites_list.pack(pady=5, fill="both", expand=True)
        self.create_station_buttons(self.favorites, self.favorites_list, "Brak ulubionych – dodaj stację!")

        # Sekcja kolejki
        self.queue_label = ctk.CTkLabel(sidebar, text="Kolejka odtwarzania", font=("Helvetica", 18, "bold"))
        self.queue_label.pack(pady=10)

        self.queue_list = ctk.CTkScrollableFrame(sidebar, width=260, height=150)
        self.queue_list.pack(pady=5, fill="both", expand=True)
        self.create_queue_buttons()

        # Przełącznik motywu
        self.theme_switch = ctk.CTkSwitch(sidebar, text="Ciemny motyw", command=self.toggle_theme)
        self.theme_switch.pack(pady=20)
        self.theme_switch.select()  # domyślnie ciemny

        # Główna treść (na start placeholder)
        self.main_frame = ctk.CTkFrame(self, fg_color="#0d0d17")
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=20, pady=20)
        self.show_placeholder_view()

        # Dolny player bar (fixed)
        self.player_bar = ctk.CTkFrame(self, height=90, corner_radius=0, fg_color="#1a1a2e")
        self.player_bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
        self.player_bar.grid_propagate(False)

        self.prev_btn = ctk.CTkButton(self.player_bar, text="<<", width=60, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.play_previous)
        self.prev_btn.pack(side="left", padx=10, pady=15)

        self.next_btn = ctk.CTkButton(self.player_bar, text=">>", width=60, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.play_next)
        self.next_btn.pack(side="left", padx=10)

        self.play_btn = ctk.CTkButton(self.player_bar, text="▶ Play", width=120, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.toggle_play)
        self.play_btn.pack(side="left", padx=30, pady=15)

        self.stop_btn = ctk.CTkButton(self.player_bar, text="■ Stop", width=120, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.stop)
        self.stop_btn.pack(side="left", padx=10)

        self.refresh_btn = ctk.CTkButton(self.player_bar, text="🔄", width=60, corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.refresh_stream)
        self.refresh_btn.pack(side="left", padx=10)

        volume_label = ctk.CTkLabel(self.player_bar, text="Głośność")
        volume_label.pack(side="left", padx=10)

        self.volume_slider = ctk.CTkSlider(self.player_bar, from_=0, to=100, number_of_steps=100, command=self.set_volume)
        self.volume_slider.set(self.volume)
        self.volume_slider.pack(side="left", padx=10, fill="x", expand=True)

        self.status_label = ctk.CTkLabel(self.player_bar, text="Nic nie gra", font=("Helvetica", 14))
        self.status_label.pack(side="right", padx=30)

    def show_placeholder_view(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()
        self.is_playing_view = False
        # Duży napis
        label = ctk.CTkLabel(self.main_frame, text="Wybierz stację lub wyszukaj", font=("Helvetica", 40, "bold"))
        label.pack(pady=50)
        # Karty
        self.create_cards()

    def show_playing_view(self):
        for widget in self.main_frame.winfo_children():
            widget.destroy()
        self.is_playing_view = True
        # Duża nazwa
        name_label = ctk.CTkLabel(self.main_frame, text=self.current_station['name'], font=("Helvetica", 60, "bold"))
        name_label.pack(pady=20)
        # Info
        info = f"Teraz gra • {self.current_station.get('bitrate', '?')} kbps • pop, dance"
        info_label = ctk.CTkLabel(self.main_frame, text=info, font=("Helvetica", 20))
        info_label.pack(pady=10)
        # Wizualizator
        self.create_visualizer()
        # Przycisk Teraz gra
        play_btn = ctk.CTkButton(self.main_frame, text="Teraz gra", font=("Helvetica", 24), corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=self.toggle_play)
        play_btn.pack(pady=20)

    def create_cards(self):
        cards = [
            {"title": "RMF FM nadaje od 1990 roku", "url": "https://pl.wikipedia.org/wiki/RMF_FM"},
            {"title": "Kanapki z awokado w 5 minut", "url": "https://www.przepisy.pl/przepis/kanapki-z-awokado"},
            {"title": "Historia radia w Polsce", "url": "https://pl.wikipedia.org/wiki/Radio_w_Polsce"},
            {"title": "Przepis na spaghetti bolognese", "url": "https://www.przepisy.pl/przepis/spaghetti-bolognese"}
        ]
        for card in cards:
            frame = ctk.CTkFrame(self.main_frame, width=300, height=150, corner_radius=10)
            frame.pack(side="left", padx=20, pady=20)
            title = ctk.CTkLabel(frame, text=card["title"], font=("Helvetica", 16), wraplength=280)
            title.pack(pady=10)
            btn = ctk.CTkButton(frame, text="Zobacz więcej", corner_radius=10, fg_color="#1F6AA5", hover_color="#144870", command=lambda u=card["url"]: webbrowser.open(u))
            btn.pack(pady=10)

    def create_visualizer(self):
        self.canvas = tk.Canvas(self.main_frame, width=600, height=300, bg="#0d0d17", highlightthickness=0)
        self.canvas.pack(pady=20)
        self.bars = []
        for i in range(30):
            bar = self.canvas.create_rectangle(i*20, 300, (i+1)*20, 300-50, fill="#1e90ff", outline="")
            self.bars.append(bar)
        self.animate_visualizer()

    def animate_visualizer(self):
        if self.is_playing_view:
            for bar in self.bars:
                height = random.randint(50, 250)
                coords = self.canvas.coords(bar)
                self.canvas.coords(bar, coords[0], 300, coords[2], 300 - height)
            self.after(100, self.animate_visualizer)

    def create_station_buttons(self, stations, parent, empty_text=""):
        for widget in parent.winfo_children():
            widget.destroy()
        if not stations and empty_text:
            label = ctk.CTkLabel(parent, text=empty_text, font=("Helvetica", 14))
            label.pack(pady=20)
            return
        for station in stations:
            frame = ctk.CTkFrame(parent)
            frame.pack(fill="x", pady=2)
            name = station['name']
            url = station['urls'][0] if station['urls'] else ''
            bitrate = station.get('bitrate', '?')
            btn = ctk.CTkButton(
                frame,
                text=f"{name} • {bitrate} kbps",
                anchor="w",
                hover_color="#4A4A4A",
                command=lambda n=name, u=station['urls']: self.play_station(n, u)
            )
            btn.pack(side="left", fill="x", expand=True)
            plus_btn = ctk.CTkButton(
                frame,
                text="+",
                width=30,
                command=lambda s=station: self.add_to_queue(s)
            )
            plus_btn.pack(side="right")
            heart_text = "❤️" if station in self.favorites else "🤍"
            heart_btn = ctk.CTkButton(
                frame,
                text=heart_text,
                width=30,
                command=lambda s=station: self.toggle_favorite(s)
            )
            heart_btn.pack(side="right")

    def create_queue_buttons(self):
        for widget in self.queue_list.winfo_children():
            widget.destroy()
        if not self.queue:
            label = ctk.CTkLabel(self.queue_list, text="Kolejka jest pusta – dodaj stację", font=("Helvetica", 14))
            label.pack(pady=20)
            return
        for i, station in enumerate(self.queue):
            frame = ctk.CTkFrame(self.queue_list)
            frame.pack(fill="x", pady=2)
            name = station['name']
            url = station['urls'][0] if station['urls'] else ''
            bitrate = station.get('bitrate', '?')
            btn = ctk.CTkButton(
                frame,
                text=f"{i+1}. {name} • {bitrate} kbps",
                anchor="w",
                hover_color="#4A4A4A",
                command=lambda n=name, u=station['urls']: self.play_station(n, u)
            )
            btn.pack(side="left", fill="x", expand=True)
            # Opcjonalnie przycisk usuwania z kolejki
            remove_btn = ctk.CTkButton(
                frame,
                text="x",
                width=30,
                command=lambda idx=i: self.remove_from_queue(idx)
            )
            remove_btn.pack(side="right")

    def add_to_queue(self, station):
        if station not in self.queue:
            self.queue.append(station)
            self.save_data()
            self.create_queue_buttons()

    def remove_from_queue(self, index):
        if 0 <= index < len(self.queue):
            del self.queue[index]
            self.save_data()
            self.create_queue_buttons()
            if self.current_index >= len(self.queue):
                self.current_index = len(self.queue) - 1

    def toggle_favorite(self, station):
        if station in self.favorites:
            self.favorites.remove(station)
        else:
            self.favorites.append(station)
        self.save_data()
        self.create_station_buttons(self.favorites, self.favorites_list)
        self.create_station_buttons(self.current_stations, self.station_list)

    def search_stations(self):
        query = self.search_entry.get().strip()
        if not query:
            return

        self.status_label.configure(text="Wyszukiwanie...")

        try:
            rb = RadioBrowser()
            stations = rb.search(name=query, country="Poland", limit=20)

            if not stations:
                self.status_label.configure(text="Nic nie znaleziono")
                return

            for station in stations:
                station['urls'] = [station.get('url_resolved') or station['url']]

            self.current_stations = stations
            self.create_station_buttons(stations, self.station_list)

            self.status_label.configure(text=f"Znaleziono {len(stations)} stacji")
        except Exception as e:
            self.status_label.configure(text=f"Błąd: {str(e)}")

    def play_station(self, name, urls):
        station = {"name": name, "urls": urls}
        if station not in self.queue:
            self.queue.append(station)
            self.save_data()
            self.create_queue_buttons()
        self.current_index = self.queue.index(station)
        self.current_station = station
        self.current_url_index = 0
        self.status_label.configure(text=f"Ładowanie {name}...")

        if self.is_playing:
            self.stop()

        self._play_url(urls[0])
        self.show_playing_view()

    def start_stream_check(self):
        if self.stream_check_timer:
            self.after_cancel(self.stream_check_timer)
        self.stream_check_timer = self.after(30000, self.check_stream)

    def check_stream(self):
        if self.player and self.is_playing:
            try:
                pos = self.player.time_pos
                if pos is None or pos < 1:  # Jeśli pozycja nie rośnie, błąd
                    self._try_next_url()
                else:
                    self.start_stream_check()
            except:
                self._try_next_url()
        else:
            self.start_stream_check()

    def play_next(self):
        if self.queue:
            self.current_index = (self.current_index + 1) % len(self.queue)
            station = self.queue[self.current_index]
            self.play_station(station['name'], station['urls'])
        else:
            self.status_label.configure(text="Kolejka pusta")

    def play_previous(self):
        if self.queue:
            self.current_index = (self.current_index - 1) % len(self.queue)
            station = self.queue[self.current_index]
            self.play_station(station['name'], station['urls'])
        else:
            self.status_label.configure(text="Kolejka pusta")

    def _play_url(self, url):
        def play_thread():
            try:
                self.player = mpv.MPV(
                    vo='null',          # bez okna wideo
                    quiet=True,
                    cache='yes',
                    cache_secs=20,
                    demuxer_max_bytes='20MiB',
                    demuxer_readahead_secs=60,
                )
                self.player.volume = self.volume
                self.player.play(url)
                self.is_playing = True
                self.play_btn.configure(text="⏸ Pauza")
                self.status_label.configure(text=f"Gram: {self.current_station['name']}")
                self.start_stream_check()
            except Exception as e:
                self.status_label.configure(text=f"Błąd odtwarzania: {str(e)}")
                self._try_next_url()

        threading.Thread(target=play_thread, daemon=True).start()

    def _try_next_url(self):
        self.current_url_index += 1
        if self.current_url_index < len(self.current_station['urls']):
            self._play_url(self.current_station['urls'][self.current_url_index])
        else:
            self.play_next()

    def refresh_stream(self):
        if self.current_station:
            self.current_url_index = 0
            self._play_url(self.current_station['urls'][0])

    def toggle_play(self):
        if self.player:
            if self.is_playing:
                self.player.pause()
                self.is_playing = False
                self.play_btn.configure(text="▶ Play")
            else:
                self.player.play()
                self.is_playing = True
                self.play_btn.configure(text="⏸ Pauza")

    def stop(self):
        if self.player:
            self.player.stop()
            self.player.terminate()
            self.player = None
        if self.stream_check_timer:
            self.after_cancel(self.stream_check_timer)
            self.stream_check_timer = None
        self.is_playing = False
        self.play_btn.configure(text="▶ Play")
        self.show_placeholder_view()
        self.status_label.configure(text="Zatrzymano")

    def set_volume(self, value):
        self.volume = int(value)
        if self.player:
            self.player.volume = self.volume

if __name__ == "__main__":
    app = RadioApp()
    app.mainloop()