"""
spotify_toggle.py

Minimiert oder restauriert Spotify.
Falls Spotify nicht läuft, wird es gestartet.

Keine externe Abhängigkeit.
"""

from __future__ import annotations

import ctypes
import logging
import os
import time
from dataclasses import dataclass

import ctypes.wintypes


# -------------------------------------------------
# Logging
# -------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
)

logger = logging.getLogger(__name__)


# -------------------------------------------------
# Konstanten
# -------------------------------------------------

SW_MINIMIZE = 6
SW_RESTORE = 9

TITLE_BUFFER = 512
PROCESS_BUFFER = 1024

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


# -------------------------------------------------
# DLLs
# -------------------------------------------------

user32 = ctypes.WinDLL(
    "user32",
    use_last_error=True,
)

kernel32 = ctypes.WinDLL(
    "kernel32",
    use_last_error=True,
)


# -------------------------------------------------
# Windows API
# -------------------------------------------------

EnumWindowsProc = ctypes.WINFUNCTYPE(
    ctypes.wintypes.BOOL,
    ctypes.wintypes.HWND,
    ctypes.wintypes.LPARAM,
)


user32.EnumWindows.argtypes = [
    EnumWindowsProc,
    ctypes.wintypes.LPARAM,
]

user32.EnumWindows.restype = ctypes.wintypes.BOOL


user32.GetWindowTextW.argtypes = [
    ctypes.wintypes.HWND,
    ctypes.wintypes.LPWSTR,
    ctypes.c_int,
]

user32.GetWindowTextW.restype = ctypes.c_int


user32.IsWindowVisible.argtypes = [
    ctypes.wintypes.HWND,
]

user32.IsWindowVisible.restype = ctypes.wintypes.BOOL


user32.IsIconic.argtypes = [
    ctypes.wintypes.HWND,
]

user32.IsIconic.restype = ctypes.wintypes.BOOL


user32.ShowWindow.argtypes = [
    ctypes.wintypes.HWND,
    ctypes.c_int,
]

user32.ShowWindow.restype = ctypes.wintypes.BOOL


user32.SetForegroundWindow.argtypes = [
    ctypes.wintypes.HWND,
]

user32.SetForegroundWindow.restype = ctypes.wintypes.BOOL


user32.GetWindowThreadProcessId.argtypes = [
    ctypes.wintypes.HWND,
    ctypes.POINTER(ctypes.wintypes.DWORD),
]

user32.GetWindowThreadProcessId.restype = ctypes.wintypes.DWORD


kernel32.OpenProcess.argtypes = [
    ctypes.wintypes.DWORD,
    ctypes.wintypes.BOOL,
    ctypes.wintypes.DWORD,
]

kernel32.OpenProcess.restype = ctypes.wintypes.HANDLE


kernel32.QueryFullProcessImageNameW.argtypes = [
    ctypes.wintypes.HANDLE,
    ctypes.wintypes.DWORD,
    ctypes.wintypes.LPWSTR,
    ctypes.POINTER(ctypes.wintypes.DWORD),
]

kernel32.QueryFullProcessImageNameW.restype = ctypes.wintypes.BOOL


kernel32.CloseHandle.argtypes = [
    ctypes.wintypes.HANDLE,
]


# -------------------------------------------------
# Daten
# -------------------------------------------------

@dataclass
class Window:
    hwnd: int
    title: str


# -------------------------------------------------
# Hilfsfunktionen
# -------------------------------------------------

def get_process_name(pid: int) -> str:
    """Ermittelt den Prozessnamen."""

    handle = kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION,
        False,
        pid,
    )

    if not handle:
        return ""

    try:
        buffer = ctypes.create_unicode_buffer(
            PROCESS_BUFFER
        )

        size = ctypes.wintypes.DWORD(
            PROCESS_BUFFER
        )

        success = kernel32.QueryFullProcessImageNameW(
            handle,
            0,
            buffer,
            ctypes.byref(size),
        )

        if success:
            return os.path.basename(
                buffer.value
            )

    finally:
        kernel32.CloseHandle(handle)

    return ""


def get_window_title(hwnd: int) -> str:
    buffer = ctypes.create_unicode_buffer(
        TITLE_BUFFER
    )

    user32.GetWindowTextW(
        hwnd,
        buffer,
        TITLE_BUFFER,
    )

    return buffer.value


# -------------------------------------------------
# Spotify finden
# -------------------------------------------------

def find_spotify_window() -> Window | None:

    result = None

    @EnumWindowsProc
    def callback(hwnd, _):

        nonlocal result

        if not user32.IsWindowVisible(hwnd):
            return True

        pid = ctypes.wintypes.DWORD()

        user32.GetWindowThreadProcessId(
            hwnd,
            ctypes.byref(pid),
        )

        process = get_process_name(
            pid.value
        )

        if process.lower() != "spotify.exe":
            return True

        title = get_window_title(hwnd)

        if title:
            result = Window(
                hwnd,
                title,
            )
            return False

        return True


    user32.EnumWindows(
        callback,
        0,
    )

    return result


# -------------------------------------------------
# Spotify starten
# -------------------------------------------------

def start_spotify() -> bool:

    try:

        os.startfile(
            "spotify:"
        )

        for _ in range(50):

            if find_spotify_window():
                return True

            time.sleep(0.1)

    except Exception as exc:

        logger.error(
            "❌ Spotify Startfehler: %s",
            exc,
        )

    return False


# -------------------------------------------------
# Toggle
# -------------------------------------------------

def toggle_spotify() -> bool:

    window = find_spotify_window()


    if not window:

        logger.info(
            "🎵 Spotify starten..."
        )

        return start_spotify()


    hwnd = window.hwnd


    if user32.IsIconic(hwnd):

        user32.ShowWindow(
            hwnd,
            SW_RESTORE,
        )

        user32.SetForegroundWindow(
            hwnd
        )

        logger.info(
            "🎵 Spotify geöffnet"
        )

    else:

        user32.ShowWindow(
            hwnd,
            SW_MINIMIZE,
        )

        logger.info(
            "🎵 Spotify minimiert"
        )


    return True



if __name__ == "__main__":
    toggle_spotify()