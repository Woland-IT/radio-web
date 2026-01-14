#!/usr/bin/env bash
# start.sh - Skrypt startowy do Pythonowej aplikacji radiowej
# Użycie: ./start.sh [nazwa_aplikacji.py]   (domyślnie radio_mpv_local.py)

set -e  # Zatrzymaj skrypt przy pierwszym błędzie

# Kolory dla czytelności
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Domyślna nazwa pliku aplikacji
APP_FILE="${1:-radio_mpv_local.py}"

# Nazwa katalogu venv
VENV_DIR="venv"

echo -e "${YELLOW}=== Uruchamianie aplikacji radiowej ===${NC}"

# 1. Sprawdź czy venv istnieje, jeśli nie – stwórz
if [ ! -d "$VENV_DIR" ]; then
    echo -e "${YELLOW}Tworzenie wirtualnego środowiska...${NC}"
    python3 -m venv "$VENV_DIR"
    if [ $? -ne 0 ]; then
        echo -e "${RED}Błąd: nie udało się utworzyć venv!${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}Wirtualne środowisko już istnieje.${NC}"
fi

# 2. Aktywacja venv
echo -e "${YELLOW}Aktywacja venv...${NC}"
source "$VENV_DIR/bin/activate"

# 3. Aktualizacja pip (opcjonalnie, ale zalecane)
echo -e "${YELLOW}Aktualizacja pip...${NC}"
python -m pip install --upgrade pip

# 4. Instalacja zależności z requirements.txt (jeśli istnieje)
if [ -f "requirements.txt" ]; then
    echo -e "${YELLOW}Instalacja zależności z requirements.txt...${NC}"
    pip install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo -e "${RED}Błąd podczas instalacji zależności!${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}Brak pliku requirements.txt – pomijam instalację.${NC}"
fi

# 5. Podstawowa lista zalecanych pakietów – instalujemy je jeśli brakuje
REQUIRED_PACKAGES="pyradios requests python-mpv"
echo -e "${YELLOW}Sprawdzanie i instalacja kluczowych pakietów...${NC}"
pip install --quiet $REQUIRED_PACKAGES

# 6. Uruchomienie aplikacji
echo -e "${GREEN}=== Uruchamianie aplikacji ===${NC}"
echo "Aplikacja: $APP_FILE"
echo "Wciśnij Ctrl+C aby zakończyć"

python "$APP_FILE" "$@"

# 7. Deaktywacja venv po zakończeniu (opcjonalne)
# deactivate

echo -e "${GREEN}=== Zakończono ===${NC}"