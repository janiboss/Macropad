"""
audio_toggle.py

Wechselt das Standard-Wiedergabegerät zwischen den beiden
Geräten, die in config.ini unter [audio] eingetragen sind.

Voraussetzung:

Install-Module AudioDeviceCmdlets -Scope CurrentUser -Force
"""

from __future__ import annotations

import logging
import subprocess
import sys

from config import AUDIO_HEADSET as HEADSET
from config import AUDIO_MONITOR as MONITOR

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)

logger = logging.getLogger(__name__)


POWERSHELL_SCRIPT = rf"""
$ErrorActionPreference = "Stop"

if (-not (Get-Module -ListAvailable AudioDeviceCmdlets)) {{
    throw "AudioDeviceCmdlets ist nicht installiert."
}}

Import-Module AudioDeviceCmdlets

$current = Get-AudioDevice -Playback

if (-not $current) {{
    throw "Aktuelles Wiedergabegerät konnte nicht ermittelt werden."
}}

if ($current.Name -match "{MONITOR}") {{
    $target = Get-AudioDevice -List |
        Where-Object {{
            $_.Type -eq "Playback" -and
            $_.Name -match "{HEADSET}"
        }} |
        Select-Object -First 1
}}
else {{
    $target = Get-AudioDevice -List |
        Where-Object {{
            $_.Type -eq "Playback" -and
            $_.Name -match "{MONITOR}"
        }} |
        Select-Object -First 1
}}

if (-not $target) {{
    throw "Zielgerät wurde nicht gefunden."
}}

Set-AudioDevice -Index $target.Index | Out-Null

Write-Output $target.Name
"""


def audio_toggle() -> str | None:
    """Wechselt das Standard-Wiedergabegerät und gibt dessen Namen zurück."""

    try:
        result = subprocess.run(
             [
                 "powershell",
                  "-NoProfile",
                  "-ExecutionPolicy",
                 "Bypass",
                 "-Command",
                 POWERSHELL_SCRIPT,
             ],
             capture_output=True,
             text=True,
             timeout=10,
             check=True,
             creationflags=CREATE_NO_WINDOW,
         )

        device_name = result.stdout.strip()
        logger.info("🔊 Audio → %s", device_name)
        return device_name

    except subprocess.CalledProcessError as exc:
        logger.error("❌ %s", exc.stderr.strip() or exc.stdout.strip())
        return None

    except subprocess.TimeoutExpired:
        logger.error("❌ PowerShell-Timeout")
        return None

    except Exception as exc:
        logger.error("❌ %s", exc)
        return None


def main() -> int:
    device_name = audio_toggle()

    if device_name:
        # Wird von macropad.py als stdout-Ausgabe für den Toast gelesen.
        print(device_name)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())