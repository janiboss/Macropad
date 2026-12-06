"""
macropad.py

Hauptsteuerung für Macropad V3 (10 Tasten).

Funktionen:
- Spotify Toggle
- Sicherung starten
- Audio Ausgabe wechseln
- Mikrofon Toggle
- Ton stumm
- Screenshot (Ausschnitt)
- PC sperren
- Lautstärke
- Mediensteuerung

Benötigt:
pip install pyserial pynput
"""

from __future__ import annotations

import ctypes
import logging
import logging.handlers
import os
import subprocess
import sys
import time

import serial
import serial.tools.list_ports

from pynput.keyboard import Key, Controller

from config import (
    BACKUP_SCRIPT,
    BAUD,
    RETRY_INTERVAL,
    SERIAL_PORT,
    TOAST_ENABLED,
    USB_KENNUNG,
)


# -------------------------------------------------
# Logging
# -------------------------------------------------

# Unter pythonw (Autostart) gibt es keine Konsole – deshalb zusaetzlich eine
# kleine Logdatei in %LOCALAPPDATA%\Macropad\macropad.log.
LOG_ORDNER = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "Macropad",
)

logger = logging.getLogger("macropad")
logger.setLevel(logging.DEBUG)          # Tastendruecke (debug) nur in der Konsole, nicht in der Datei

if sys.stderr is not None:
    _konsole = logging.StreamHandler()
    _konsole.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_konsole)

try:
    os.makedirs(LOG_ORDNER, exist_ok=True)
    _datei = logging.handlers.RotatingFileHandler(
        os.path.join(LOG_ORDNER, "macropad.log"),
        maxBytes=256 * 1024,
        backupCount=1,
        encoding="utf-8",
    )
    _datei.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%d.%m.%Y %H:%M:%S"))
    _datei.setLevel(logging.INFO)
    logger.addHandler(_datei)
except OSError:
    pass


# -------------------------------------------------
# Pfade
# -------------------------------------------------

SCRIPT_DIR = os.path.dirname(
    os.path.abspath(__file__)
)


SPOTIFY_SCRIPT = os.path.join(
    SCRIPT_DIR,
    "spotify_toggle.py",
)

AUDIO_SCRIPT = os.path.join(
    SCRIPT_DIR,
    "audio_toggle.py",
)

MIC_SCRIPT = os.path.join(
    SCRIPT_DIR,
    "mic_toggle.py",
)


# -------------------------------------------------
# Windows
# -------------------------------------------------

CREATE_NO_WINDOW = getattr(
    subprocess,
    "CREATE_NO_WINDOW",
    0x08000000,
)



# -------------------------------------------------
# Windows Toast
# -------------------------------------------------

def show_toast(message: str):
    if not TOAST_ENABLED:
        return

    ps=(
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null; "
        "$template=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText01); "
        "$template.SelectSingleNode('//text[@id=1]').InnerText='%s'; "
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('PowerShell').Show([Windows.UI.Notifications.ToastNotification]::new($template))"
    ) % message.replace("'","''")
    subprocess.run(["powershell","-Command",f"& {{ {ps} }}"],creationflags=CREATE_NO_WINDOW,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)


# -------------------------------------------------
# Keyboard
# -------------------------------------------------

kb = Controller()


# -------------------------------------------------
# Script Starter
# -------------------------------------------------

def run_script(
    script: str,
    name: str,
):
    """
    Startet ein externes Python-Skript
    ohne sichtbares Fenster.
    """

    try:

        result = subprocess.run(
            [
                sys.executable,
                script,
            ],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=CREATE_NO_WINDOW,
        )


        output = result.stdout.strip()


        if result.returncode == 0:

            if output:
                logger.info(
                    f"[{name}] {output}"
                )
            return output

        else:

            logger.error(
                f"[{name}] Fehler:"
                f" {result.stderr.strip()}"
            )


    except subprocess.TimeoutExpired:

        logger.error(
            f"[{name}] Timeout"
        )


    except FileNotFoundError:

        logger.error(
            f"[{name}] Script nicht gefunden"
        )


    except Exception as exc:

        logger.error(
            f"[{name}] {exc}"
        )
    return None



# -------------------------------------------------
# Aktionen
# -------------------------------------------------

def spotify_toggle():

    run_script(
        SPOTIFY_SCRIPT,
        "SPOTIFY",
    )


def audio_toggle():

    output = run_script(
        AUDIO_SCRIPT,
        "AUDIO",
    )

    show_toast(output or "Audio-Ausgabegerät gewechselt")


def mic_toggle():

    output = run_script(
        MIC_SCRIPT,
        "MIC",
    )

    show_toast(output or "Mikrofon gewechselt")


def start_backup():
    """
    Startet die Sicherung in einem eigenen
    Fenster - wie ein Doppelklick auf die .bat.
    """

    if not BACKUP_SCRIPT:

        logger.info(
            "[SICHERUNG] keine Datei in config.ini eingetragen"
        )
        return

    try:

        os.startfile(
            BACKUP_SCRIPT,
            cwd=os.path.dirname(
                os.path.abspath(BACKUP_SCRIPT)
            ),
        )

    except OSError as exc:

        logger.error(
            f"[SICHERUNG] Start fehlgeschlagen: {exc}"
        )

        show_toast("Sicherung konnte nicht gestartet werden")
        return


    logger.info(
        "[SICHERUNG] gestartet"
    )

    show_toast("Sicherung gestartet")



def volume_down():

    kb.tap(
        Key.media_volume_down
    )


def volume_up():

    kb.tap(
        Key.media_volume_up
    )


def previous():

    kb.tap(
        Key.media_previous
    )


def play_pause():

    kb.tap(
        Key.media_play_pause
    )


def next_track():

    kb.tap(
        Key.media_next
    )


def mute():

    kb.tap(
        Key.media_volume_mute
    )


def screenshot():
    """Win+Umschalt+S: Ausschnitt waehlen."""

    with kb.pressed(Key.cmd, Key.shift):
        kb.tap("s")


def lock_pc():

    # Win+L laesst sich nicht simulieren, deshalb direkt ueber die Windows-API.
    if not ctypes.windll.user32.LockWorkStation():

        logger.error(
            "[SPERREN] fehlgeschlagen"
        )



# -------------------------------------------------
# Button Mapping
# -------------------------------------------------

actions = {

    "SPOTIFY":
        spotify_toggle,

    "BACKUP":
        start_backup,

    "MUTE":
        mute,

    "SCREENSHOT":
        screenshot,

    "LOCK":
        lock_pc,

    "AUDIO_TOGGLE":
        audio_toggle,

    "MIC_TOGGLE":
        mic_toggle,

    "VOL_DOWN":
        volume_down,

    "VOL_UP":
        volume_up,

    "PREV":
        previous,

    "PLAYPAUSE":
        play_pause,

    "NEXT":
        next_track,
}



# -------------------------------------------------
# Serial Port
# -------------------------------------------------

def get_requested_port():
    """
    Rangfolge: Kommandozeilenargument, sonst der Wert
    aus config.ini bzw. der Umgebungsvariable MACROPAD_PORT.
    """

    if len(sys.argv) > 1:
        return sys.argv[1]

    return SERIAL_PORT



def usb_kennung(port) -> str:
    """ "303A:80C2" fuer USB-Geraete, "" fuer Bluetooth-, ACPI- und andere Ports."""

    if port.vid is None or port.pid is None:
        return ""

    return f"{port.vid:04X}:{port.pid:04X}"


def find_macropad_port(ports=None):

    if ports is None:
        ports = list(
            serial.tools.list_ports.comports()
        )


    requested = get_requested_port()


    # bevorzugter Port
    if requested:

        for port in ports:

            if port.device == requested:
                return port.device


    # Nur echte USB-Geraete: Bluetooth-Ports (COM10/COM11) haben keine
    # USB-Kennung und wuerden beim Oeffnen eine Funkverbindung aufbauen.
    usb = [port for port in ports if usb_kennung(port)]


    # Mit bekannter Kennung nur genau dieses Geraet. Stecken zwei davon,
    # lieber keins als das falsche (etwa ein Board, das gerade geflasht wird).
    if USB_KENNUNG:

        passend = [
            port for port in usb
            if usb_kennung(port) == USB_KENNUNG
        ]

        return passend[0].device if len(passend) == 1 else None


    keywords = [
        "CH340",
        "USB SERIAL",
        "CP210",
        "FTDI",
        "USB-TO-UART",
    ]


    for port in usb:

        info = (
            (port.description or "")
            +
            (port.hwid or "")
        ).upper()


        if any(
            key in info
            for key in keywords
        ):
            return port.device


    return None


# -------------------------------------------------
# Nur einmal laufen
# -------------------------------------------------

_SPERRE = None


def schon_gestartet() -> bool:
    """Laeuft macropad.py schon? (benannter Mutex, wie bei PC-Sicherung)"""

    # Name bewusst wie in V2: beide suchen dasselbe USB-Geraet und
    # sollen deshalb nie gleichzeitig laufen.

    global _SPERRE

    if not sys.platform.startswith("win"):
        return False

    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]

    _SPERRE = k32.CreateMutexW(None, False, "Local\\Macropad-V2")

    return bool(_SPERRE) and k32.GetLastError() == 183   # ERROR_ALREADY_EXISTS



# -------------------------------------------------
# Hauptschleife
# -------------------------------------------------

def main():

    if schon_gestartet():

        logger.info(
            "[=] Macropad laeuft schon - zweiter Start beendet"
        )

        return


    logger.info(
        "[=] Macropad V3 gestartet"
    )


    gesucht_gemeldet = False


    while True:


        port = find_macropad_port()


        if not port:

            # Nur einmal melden, nicht alle paar Sekunden
            if not gesucht_gemeldet:

                logger.info(
                    f"⏳ Kein Macropad gefunden "
                    f"(suche alle {RETRY_INTERVAL:g}s weiter)"
                )

                gesucht_gemeldet = True

            time.sleep(
                RETRY_INTERVAL
            )

            continue



        logger.info(
            f"✓ Verbinde mit {port}"
        )


        try:

            with serial.Serial(
                port,
                BAUD,
                timeout=1,
            ) as ser:


                logger.info(
                    "✓ Macropad verbunden"
                )

                gesucht_gemeldet = False


                while True:


                    command = (
                        ser.readline()
                        .decode(
                            "utf-8",
                            errors="ignore",
                        )
                        .strip()
                        .upper()
                    )


                    if not command:
                        continue



                    action = actions.get(
                        command
                    )


                    if action:

                        logger.debug(
                            f"→ {command}"
                        )

                        action()


                    else:

                        logger.warning(
                            f"Unbekannter Befehl: {command}"
                        )



        except serial.SerialException as exc:

            logger.error(
                f"❌ Serial Fehler: {exc}"
            )

            time.sleep(
                RETRY_INTERVAL
            )



        except KeyboardInterrupt:

            logger.info(
                "👋 Macropad beendet"
            )

            break



        except Exception as exc:

            logger.error(
                f"❌ Fehler: {exc}"
            )

            time.sleep(
                RETRY_INTERVAL
            )



if __name__ == "__main__":
    main()