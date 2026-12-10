#!/bin/bash

# Interrompi lo script in caso di errore
set -e

INSTALL_DIR="$HOME/grib2-downloader"
REPO_URL="https://github.com/enrico-gpe/grib2-downloader.git"

echo "=== Configurazione Weather GRIB2 Downloader per macOS ==="

# 1. Controllo rigoroso di Homebrew (senza installazione automatica)
if ! command -v brew &> /dev/null; then
    echo ""
    echo "[!] ERRORE: Homebrew non è installato sul tuo Mac."
    echo "    Homebrew è necessario per installare le librerie meteorologiche di sistema."
    echo ""
    echo "    Per installarlo, apri il Terminale e incolla questo comando ufficiale:"
    echo '    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    echo ""
    echo "    Una volta completata l'installazione di Homebrew, rilancia questo script."
    echo ""
    exit 1
fi

BREW_PREFIX="$(brew --prefix)"
BREW_PYTHON="$BREW_PREFIX/bin/python3"

# 2. Clona o aggiorna il repository da GitHub
if [ -d "$INSTALL_DIR" ]; then
    echo "[*] Cartella esistente trovata in $INSTALL_DIR. Aggiornamento in corso (git pull)..."
    cd "$INSTALL_DIR"
    git pull
else
    echo "[*] Clonazione del repository da GitHub..."
    git clone "$REPO_URL" "$INSTALL_DIR"
    cd "$INSTALL_DIR"
fi

# 3. Installazione dipendenze di sistema (eccodes, python3)
echo "[*] Aggiornamento Homebrew e installazione dipendenze (eccodes, python3)..."
brew update
brew install eccodes python3

# Verifica che il binario Python di Homebrew sia presente
if [ ! -x "$BREW_PYTHON" ]; then
    echo "[!] ERRORE: Impossibile trovare Python in $BREW_PYTHON"
    exit 1
fi

# 4. Configurazione e autoriparazione dell'ambiente virtuale Python (venv)
echo "[*] Configurazione dell'ambiente virtuale Python..."
if [ -d "venv" ]; then
    # Controlla se il venv esistente funziona ancora o se si è rotto dopo un brew upgrade
    if ! venv/bin/python3 --version &> /dev/null; then
        echo "[!] Rilevato venv obsoleto o rotto (probabile aggiornamento Python). Ricreazione in corso..."
        rm -rf venv
    fi
fi

if [ ! -d "venv" ]; then
    "$BREW_PYTHON" -m venv venv
    echo "[+] Venv creato con successo utilizzando $BREW_PYTHON."
else
    echo "[*] Venv esistente verificato e funzionante."
fi

# 5. Installazione e aggiornamento delle librerie Python
echo "[*] Installazione delle librerie Python da requirements.txt..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 6. Creazione del lanciatore sulla Scrivania
DESKTOP_DIR="$HOME/Desktop"
LAUNCHER_PATH="$DESKTOP_DIR/GFS-ICON Downloader.command"

echo "[*] Creazione del lanciatore sulla Scrivania..."
cat << EOF > "$LAUNCHER_PATH"
#!/bin/bash
cd "\$(dirname "\$0")"
cd "$INSTALL_DIR"
source venv/bin/activate
python3 main.py
EOF

chmod +x "$LAUNCHER_PATH"

echo ""
echo "=== Installazione completata con successo! ==="
echo "Trovi l'icona 'GFS-ICON Downloader.command' direttamente sulla tua Scrivania."
