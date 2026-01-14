import streamlit as st
import json
from pyradios import RadioBrowser
import random

# ────────────────────────────────────────────────
# Konfiguracja strony
# ────────────────────────────────────────────────
st.set_page_config(
    page_title="Radio PL 📻",
    page_icon="📻",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ────────────────────────────────────────────────
# Sesja – ulubione i kolejka
# ────────────────────────────────────────────────
if "favorites" not in st.session_state:
    st.session_state.favorites = []
if "queue" not in st.session_state:
    st.session_state.queue = []
if "current_index" not in st.session_state:
    st.session_state.current_index = -1
if "now_playing" not in st.session_state:
    st.session_state.now_playing = None

# ────────────────────────────────────────────────
# Wczytaj ulubione z pliku (opcjonalnie – na start)
# ────────────────────────────────────────────────
@st.cache_data
def load_initial_favorites():
    try:
        with open("ulubione.json", "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("favorites", [])
    except:
        return []

if len(st.session_state.favorites) == 0:
    st.session_state.favorites = load_initial_favorites()

# ────────────────────────────────────────────────
# Sidebar – wyszukiwanie + ulubione + kolejka
# ────────────────────────────────────────────────
with st.sidebar:

    st.title("Radio PL 📻")

    query = st.text_input("Szukaj stacji (RMF, Eska, rock, news...)", "")
    if st.button("Szukaj", use_container_width=True) or query:
        if query:
            with st.spinner("Wyszukuję..."):
                try:
                    rb = RadioBrowser()
                    results = rb.search(name=query, country="Poland", limit=25)
                    st.session_state.search_results = results
                except Exception as e:
                    st.error(f"Błąd wyszukiwania: {e}")
                    st.session_state.search_results = []

    # Ulubione
    st.markdown("### ❤️ Ulubione")
    if not st.session_state.favorites:
        st.info("Brak ulubionych")
    for station in st.session_state.favorites:
        col1, col2 = st.columns([8, 1])
        with col1:
            if st.button(station["name"], key=f"fav_{station['name']}", use_container_width=True):
                urls = station.get("urls", [station.get("url", "")])
                st.session_state.now_playing = {"name": station["name"], "urls": urls}
                st.session_state.current_index = -1  # nie z kolejki
        with col2:
            if st.button("🗑", key=f"del_fav_{station['name']}"):
                st.session_state.favorites = [s for s in st.session_state.favorites if s["name"] != station["name"]]

    # Kolejka
    st.markdown("### Kolejka odtwarzania")
    if not st.session_state.queue:
        st.info("Kolejka pusta")
    for i, stn in enumerate(st.session_state.queue):
        col1, col2 = st.columns([8, 1])
        with col1:
            label = f"{i+1}. {stn['name']}"
            if st.button(label, key=f"q_{i}", use_container_width=True):
                st.session_state.now_playing = stn
                st.session_state.current_index = i
        with col2:
            if st.button("×", key=f"rm_{i}"):
                st.session_state.queue.pop(i)
                if st.session_state.current_index == i:
                    st.session_state.now_playing = None
                st.rerun()

# ────────────────────────────────────────────────
# Główna przestrzeń
# ────────────────────────────────────────────────
st.title("Radio PL – streamlit wersja")

if st.session_state.now_playing:
    station = st.session_state.now_playing
    name = station["name"]
    urls = station.get("urls", [])

    st.subheader(f"Teraz gra: **{name}**")

    good_url = None
    for url in urls:
        if "://" in url:
            good_url = url
            break

    if good_url:
        # Najpierw próbujemy autoplay
        try:
            st.audio(good_url, format="audio/aac", autoplay=True)
        except:
            st.audio(good_url, format="audio/mpeg", autoplay=True)

        st.caption("Jeśli dźwięk się nie włącza → kliknij link poniżej (działa prawie zawsze)")
        st.markdown(f"[Otwórz stację w nowej karcie]({good_url})", unsafe_allow_html=True)

    else:
        st.error("Brak poprawnego URL do odtwarzania")

    # Przyciski sterowania
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("⏮ Poprzednia"):
            if st.session_state.current_index > 0:
                st.session_state.current_index -= 1
                st.session_state.now_playing = st.session_state.queue[st.session_state.current_index]
                st.rerun()
    with col2:
        if st.button("⏹ Stop"):
            st.session_state.now_playing = None
            st.rerun()
    with col3:
        if st.button("⏭ Następna"):
            if st.session_state.current_index + 1 < len(st.session_state.queue):
                st.session_state.current_index += 1
                st.session_state.now_playing = st.session_state.queue[st.session_state.current_index]
                st.rerun()

else:
    st.info("Wybierz stację z wyszukiwania lub ulubionych → kliknij nazwę")

# ────────────────────────────────────────────────
# Wyniki wyszukiwania
# ────────────────────────────────────────────────
if "search_results" in st.session_state and st.session_state.search_results:
    st.markdown("### Wyniki wyszukiwania")
    for station in st.session_state.search_results:
        col1, col2, col3 = st.columns([5, 2, 1])
        with col1:
            st.write(station["name"])
        with col2:
            bitrate = station.get("bitrate", "?")
            st.caption(f"{bitrate} kbps")
        with col3:
            if st.button("Odtwórz", key=f"play_{station['name']}"):
                urls = [station.get("url_resolved") or station["url"]]
                st.session_state.now_playing = {"name": station["name"], "urls": urls}
                # Dodajemy do kolejki jeśli nie ma
                if not any(s["name"] == station["name"] for s in st.session_state.queue):
                    st.session_state.queue.append(st.session_state.now_playing)
                st.session_state.current_index = len(st.session_state.queue) - 1
                st.rerun()

            if st.button("❤️", key=f"addfav_{station['name']}"):
                if not any(s["name"] == station["name"] for s in st.session_state.favorites):
                    st.session_state.favorites.append({
                        "name": station["name"],
                        "urls": [station.get("url_resolved") or station["url"]],
                        "bitrate": station.get("bitrate", "?")
                    })
                st.rerun()