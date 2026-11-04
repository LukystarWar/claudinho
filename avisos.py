"""Avisos fora da janela: som, VS Code, Telegram e o tempo que você está longe do teclado."""

import ctypes
import shutil
import subprocess
import sys
import winsound
from ctypes import wintypes
from pathlib import Path

SEM_JANELA = 0x08000000                         # CREATE_NO_WINDOW: nada de terminal piscando


def tocar(caminho):
    """Toca um .wav sem travar (não faz nada se o arquivo não existir)."""
    if caminho and Path(caminho).is_file():
        winsound.PlaySound(str(caminho), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


def abrir_vscode(pasta):
    """`code <pasta>`: se a pasta já está aberta, o VS Code só traz a janela dela para a frente."""
    code = shutil.which("code")
    if not code or not pasta:
        return False
    subprocess.Popen([code, pasta], creationflags=SEM_JANELA, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def telegram(script, texto):
    """Manda o texto pelo telegram-api (c:/xampp/htdocs/telegram-api/telegram.py)."""
    if not script or not Path(script).is_file():
        return False
    subprocess.Popen([sys.executable, script, "texto", texto], creationflags=SEM_JANELA,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


class _LastInput(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def ocioso_segundos():
    """Segundos desde o último teclado ou mouse (GetLastInputInfo do Windows)."""
    info = _LastInput()
    info.cbSize = ctypes.sizeof(_LastInput)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    agora = ctypes.windll.kernel32.GetTickCount() & 0xFFFFFFFF
    return ((agora - info.dwTime) & 0xFFFFFFFF) / 1000.0
