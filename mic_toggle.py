"""
mic_toggle.py

Schaltet das Standard-Mikrofon stumm/aktiv.

Benötigt:
Install-Module AudioDeviceCmdlets -Scope CurrentUser -Force
"""

from __future__ import annotations

import logging
import subprocess
import sys


logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)

logger = logging.getLogger(__name__)


CREATE_NO_WINDOW = getattr(
    subprocess,
    "CREATE_NO_WINDOW",
    0x08000000,
)


POWERSHELL_SCRIPT = r"""
$ErrorActionPreference = "Stop"

if (-not (Get-Module -ListAvailable AudioDeviceCmdlets)) {
    throw "AudioDeviceCmdlets nicht installiert."
}

Import-Module AudioDeviceCmdlets

Set-AudioDevice -RecordingMuteToggle | Out-Null

$mic = Get-AudioDevice -Recording
$muted = Get-AudioDevice -RecordingMute

$status = if ($muted) { "Stumm" } else { "Aktiv" }

Write-Output "$($mic.Name)|$status"
"""


def mic_toggle() -> str | None:
    """Toggle Mikrofon mute/unmute. Gibt 'Name: Status' zurück."""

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
            timeout=5,
            creationflags=CREATE_NO_WINDOW,
            check=True,
        )

        raw = result.stdout.strip()
        name, _, status = raw.partition("|")
        status = status or "?"
        message = f"{name}: {status}"

        icon = "🔇" if status == "Stumm" else "🎤"
        logger.info(
            "%s Mikrofon → %s",
            icon,
            message,
        )

        return message


    except subprocess.CalledProcessError as exc:

        logger.error(
            "❌ MIC Fehler: %s",
            exc.stderr.strip(),
        )

        return None


    except subprocess.TimeoutExpired:

        logger.error(
            "❌ MIC Timeout"
        )

        return None


    except Exception as exc:

        logger.error(
            "❌ MIC Fehler: %s",
            exc,
        )

        return None


def main() -> int:
    message = mic_toggle()

    if message:
        # Wird von macropad.py als stdout-Ausgabe für den Toast gelesen.
        print(message)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())