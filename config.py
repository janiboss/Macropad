"""
config.py

Laedt die Einstellungen aus ../config.ini und stellt sie als Konstanten
bereit. Fehlt die Datei oder ein einzelner Wert, greifen die Standardwerte
unten - die Skripte laufen dadurch auch ohne config.ini.

Benutzung:

    from config import SERIAL_PORT, BAUD
"""

from __future__ import annotations

import configparser
import os


# -------------------------------------------------
# Pfade
# -------------------------------------------------

PROJECT_DIR = os.path.dirname(
    os.path.dirname(
        os.path.abspath(__file__)
    )
)

CONFIG_PATH = os.path.join(
    PROJECT_DIR,
    "config.ini",
)


# -------------------------------------------------
# Standardwerte
# -------------------------------------------------

DEFAULTS = {
    "serial": {
        "port": "COM5",
        "baud": "9600",
        "retry_interval": "2",
        # VID:PID des Macropads (ESP32-S2 Mini). Leer = alte Suche nach CH340/CP210/FTDI.
        "usb_kennung": "303A:80C2",
    },
    "audio": {
        "monitor": "Wegavision",
        "headset": "G435",
    },
    "benachrichtigungen": {
        "toast": "true",
    },
    "sicherung": {
        "datei": r"C:\Users\Janib\Desktop\Projekte\Apps\Sicherung\Sicherung starten.bat",
    },
}


# -------------------------------------------------
# Einlesen
# -------------------------------------------------

def load() -> configparser.ConfigParser:
    """Liest config.ini ueber die Standardwerte."""

    parser = configparser.ConfigParser()
    parser.read_dict(DEFAULTS)
    parser.read(CONFIG_PATH, encoding="utf-8")

    return parser


_cfg = load()


# -------------------------------------------------
# Einstellungen
# -------------------------------------------------

# Rangfolge: Umgebungsvariable schlaegt config.ini.
# Das Kommandozeilenargument wertet macropad.py selbst aus.
SERIAL_PORT = (
    os.getenv("MACROPAD_PORT")
    or _cfg.get("serial", "port")
)

BAUD = _cfg.getint("serial", "baud")

RETRY_INTERVAL = _cfg.getfloat("serial", "retry_interval")

# Grossschreibung wie in der Hardware-ID von Windows, z. B. "303A:80C2".
USB_KENNUNG = _cfg.get("serial", "usb_kennung").strip().upper()

AUDIO_MONITOR = _cfg.get("audio", "monitor")

AUDIO_HEADSET = _cfg.get("audio", "headset")

TOAST_ENABLED = _cfg.getboolean("benachrichtigungen", "toast")

# Leer = langer Druck auf SPOTIFY tut nichts.
# Anfuehrungszeichen um den Pfad sind erlaubt.
BACKUP_SCRIPT = _cfg.get("sicherung", "datei").strip().strip('"')
