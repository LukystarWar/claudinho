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


def janelas_vscode():
    """Janelas visíveis do VS Code, da mais recente para a mais antiga: [(hwnd, título)]."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    achadas = []

    def cada(hwnd, _):
        tamanho = user32.GetWindowTextLengthW(hwnd)
        if not user32.IsWindowVisible(hwnd) or not tamanho:
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        processo = kernel32.OpenProcess(0x1000, False, pid.value)    # PROCESS_QUERY_LIMITED_INFORMATION
        if not processo:
            return True
        nome, n = ctypes.create_unicode_buffer(260), wintypes.DWORD(260)
        kernel32.QueryFullProcessImageNameW(processo, 0, nome, ctypes.byref(n))
        kernel32.CloseHandle(processo)
        if nome.value.lower().endswith("\\code.exe"):
            titulo = ctypes.create_unicode_buffer(tamanho + 1)
            user32.GetWindowTextW(hwnd, titulo, tamanho + 1)
            achadas.append((hwnd, titulo.value))
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cada), 0)
    return achadas                                   # EnumWindows já vem na ordem de cima para baixo


def escolher_janela(janelas, projeto):
    """A que tem o nome do projeto no título; senão, a usada por último (workspace com várias pastas)."""
    alvo = (projeto or "").lower()
    for hwnd, titulo in janelas:
        if alvo and alvo in titulo.lower():
            return hwnd
    return janelas[0][0] if janelas else None


def trazer_para_frente(hwnd):
    """Restaura se estiver minimizada e põe na frente (o Windows só deixa com a fila de entrada ligada)."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)                   # SW_RESTORE
    frente = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
    eu = kernel32.GetCurrentThreadId()
    user32.AttachThreadInput(eu, frente, True)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    user32.AttachThreadInput(eu, frente, False)


def focar_vscode(projeto, pasta):
    """Traz para a frente a janela do VS Code já aberta; só abre uma nova se não houver nenhuma."""
    hwnd = escolher_janela(janelas_vscode(), projeto)
    if hwnd:
        trazer_para_frente(hwnd)
        return True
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


# ---------------- tela cheia ----------------

CLASSES_DO_SHELL = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd"}


class _MonitorInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD)]


def tela_cheia():
    """Janela em primeiro plano cobrindo o monitor inteiro (vídeo, jogo, apresentação).
    Maximizada com moldura não conta: ela só passa da borda quando a barra de tarefas some."""
    user32 = ctypes.windll.user32
    user32.MonitorFromWindow.restype = ctypes.c_void_p
    user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MonitorInfo)]
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    classe = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, classe, 256)
    if classe.value in CLASSES_DO_SHELL:
        return False
    estilo = user32.GetWindowLongW(hwnd, -16)                       # GWL_STYLE
    if user32.IsZoomed(hwnd) and estilo & (0x00C00000 | 0x00040000):  # WS_CAPTION | WS_THICKFRAME
        return False
    janela = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(janela)):
        return False
    info = _MonitorInfo()
    info.cbSize = ctypes.sizeof(_MonitorInfo)
    monitor = user32.MonitorFromWindow(hwnd, 2)                     # MONITOR_DEFAULTTONEAREST
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    return janela.left <= m.left and janela.top <= m.top and janela.right >= m.right and janela.bottom >= m.bottom


# ---------------- iniciar com o Windows ----------------

CHAVE_INICIO = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALOR_INICIO = "claudinho"


def comando_de_inicio(app_py):
    """pythonw do mesmo ambiente (sem terminal) abrindo este app.py."""
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw if pythonw.exists() else sys.executable}" "{app_py}"'


def inicia_com_windows(app_py):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_INICIO) as chave:
            return winreg.QueryValueEx(chave, VALOR_INICIO)[0] == comando_de_inicio(app_py)
    except OSError:
        return False


def definir_inicio_com_windows(ligado, app_py):
    """Só para este usuário (HKCU). Devolve True se conseguiu."""
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CHAVE_INICIO) as chave:
            if ligado:
                winreg.SetValueEx(chave, VALOR_INICIO, 0, winreg.REG_SZ, comando_de_inicio(app_py))
            else:
                try:
                    winreg.DeleteValue(chave, VALOR_INICIO)
                except FileNotFoundError:
                    pass
    except OSError:
        return False
    return True
