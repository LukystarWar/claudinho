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


def _exe_da_janela(hwnd):
    """Nome do executável dono da janela (minúsculo), ou "" se não der para saber."""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    processo = kernel32.OpenProcess(0x1000, False, pid.value)    # PROCESS_QUERY_LIMITED_INFORMATION
    if not processo:
        return ""
    nome, n = ctypes.create_unicode_buffer(260), wintypes.DWORD(260)
    kernel32.QueryFullProcessImageNameW(processo, 0, nome, ctypes.byref(n))
    kernel32.CloseHandle(processo)
    return Path(nome.value).name.lower()


def janelas_vscode():
    """Janelas visíveis do VS Code, da mais recente para a mais antiga: [(hwnd, título)]."""
    user32 = ctypes.windll.user32
    achadas = []

    def cada(hwnd, _):
        tamanho = user32.GetWindowTextLengthW(hwnd)
        if not user32.IsWindowVisible(hwnd) or not tamanho:
            return True
        if _exe_da_janela(hwnd) == "code.exe":
            titulo = ctypes.create_unicode_buffer(tamanho + 1)
            user32.GetWindowTextW(hwnd, titulo, tamanho + 1)
            achadas.append((hwnd, titulo.value))
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cada), 0)
    return achadas                                   # EnumWindows já vem na ordem de cima para baixo


TITULOS_PARADO = {"Spotify", "Spotify Premium", "Spotify Free"}


def musica_nos_titulos(titulos):
    """Tocando, o título da janela do Spotify é "artista - faixa"; parado, é o nome do app."""
    return any(t and t not in TITULOS_PARADO for t in titulos)


def spotify_tocando():
    """Há música no app do Spotify? Os títulos só são lidos aqui dentro e não saem desta função."""
    user32 = ctypes.windll.user32
    titulos = []

    def cada(hwnd, _):
        classe = ctypes.create_unicode_buffer(32)
        user32.GetClassNameW(hwnd, classe, 32)                 # filtrar antes de olhar o exe é bem mais barato
        tamanho = user32.GetWindowTextLengthW(hwnd)
        if classe.value == "Chrome_WidgetWin_1" and tamanho and _exe_da_janela(hwnd) == "spotify.exe":
            titulo = ctypes.create_unicode_buffer(tamanho + 1)
            user32.GetWindowTextW(hwnd, titulo, tamanho + 1)
            titulos.append(titulo.value)
        return True

    user32.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cada), 0)
    return musica_nos_titulos(titulos)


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
    """Manda o texto pelo script de Telegram do config (`telegram_script`)."""
    if not script or not Path(script).is_file():
        return False
    subprocess.Popen([sys.executable, script, "texto", texto], creationflags=SEM_JANELA,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


# ---------------- atalho global ----------------

WM_HOTKEY = 0x0312
ID_ATALHO = 0xC1A0
MODIFICADORES = {"ctrl": 0x0002, "alt": 0x0001, "shift": 0x0004, "win": 0x0008}
SEM_REPETIR = 0x4000                            # MOD_NOREPEAT


def ler_atalho(texto):
    """"ctrl+alt+c" -> (modificadores, tecla virtual) ou None se não der para entender."""
    partes = [p.strip().lower() for p in str(texto or "").split("+") if p.strip()]
    if len(partes) < 2:
        return None
    *mods, tecla = partes
    if any(m not in MODIFICADORES for m in mods):
        return None
    if len(tecla) == 1 and tecla.isalnum():
        vk = ord(tecla.upper())
    elif tecla.startswith("f") and tecla[1:].isdigit() and 1 <= int(tecla[1:]) <= 12:
        vk = 0x70 + int(tecla[1:]) - 1
    else:
        return None
    return sum(MODIFICADORES[m] for m in set(mods)), vk


def registrar_atalho(hwnd, texto):
    """Registra o atalho global para esta janela. False se inválido ou se outro programa já usa."""
    lido = ler_atalho(texto)
    if not lido:
        return False
    user32 = ctypes.windll.user32
    user32.UnregisterHotKey(wintypes.HWND(hwnd), ID_ATALHO)
    return bool(user32.RegisterHotKey(wintypes.HWND(hwnd), ID_ATALHO, lido[0] | SEM_REPETIR, lido[1]))


def eh_atalho(endereco_msg):
    """A mensagem nativa (MSG*) que o Qt entrega no nativeEvent é o nosso atalho?"""
    msg = wintypes.MSG.from_address(int(endereco_msg))
    return msg.message == WM_HOTKEY and msg.wParam == ID_ATALHO


# ---------------- clima ----------------

def buscar_clima(latitude, longitude):
    """Tempo agora pelo Open-Meteo (sem chave). Só manda as coordenadas. None se falhar."""
    import json
    import urllib.request
    url = ("https://api.open-meteo.com/v1/forecast?latitude={:.2f}&longitude={:.2f}"
           "&current=apparent_temperature,precipitation,weather_code").format(latitude, longitude)
    pedido = urllib.request.Request(url, headers={"User-Agent": "claudinho"})
    try:
        with urllib.request.urlopen(pedido, timeout=8) as resposta:
            return json.loads(resposta.read().decode("utf-8"))
    except (OSError, ValueError):
        return None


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


# ---------------- onde estão as janelas ----------------

def _retangulo_util(hwnd):
    """(esq, topo, dir, base) em pixels físicos se a janela é de um programa à vista; senão None."""
    user32, dwm = ctypes.windll.user32, ctypes.windll.dwmapi
    if not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
        return None
    if user32.GetWindowLongW(hwnd, -20) & (0x80 | 0x20):         # GWL_EXSTYLE: ferramenta ou atravessável
        return None
    oculta = wintypes.DWORD()                                    # DWMWA_CLOAKED: outra área de trabalho etc.
    dwm.DwmGetWindowAttribute(wintypes.HWND(hwnd), 14, ctypes.byref(oculta), ctypes.sizeof(oculta))
    if oculta.value:
        return None
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == ctypes.windll.kernel32.GetCurrentProcessId():
        return None
    classe = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, classe, 256)
    if classe.value in CLASSES_DO_SHELL:
        return None
    r = wintypes.RECT()                                          # moldura visível, sem a sombra
    if dwm.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(r), ctypes.sizeof(r)):
        if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
    return r.left, r.top, r.right, r.bottom


def janela_no_ponto(x, y):
    """(exe, retângulo) da janela de programa mais à frente que cobre o ponto físico; ("", None) se nenhuma."""
    achada = ["", None]

    def cada(hwnd, _):
        r = _retangulo_util(hwnd)
        if r and r[0] <= x < r[2] and r[1] <= y < r[3]:
            achada[:] = _exe_da_janela(hwnd), r
            return False
        return True

    ctypes.windll.user32.EnumWindows(
        ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cada), 0)
    return tuple(achada)


def janela_da_frente():
    """Retângulo físico da janela em uso (None se maximizada, área de trabalho ou o próprio claudinho)."""
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd or user32.IsZoomed(hwnd):
        return None
    return _retangulo_util(hwnd)


def frente_neutra():
    """Em primeiro plano está a barra de tarefas ou uma janela do próprio claudinho (o menu da bandeja
    deixa uma delas na frente ao fechar): isso não diz que a janela de baixo sumiu."""
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value == ctypes.windll.kernel32.GetCurrentProcessId():
        return True
    classe = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, classe, 256)
    return classe.value in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd")


def manter_no_topo(hwnd):
    """Volta para cima da barra de tarefas sem roubar o foco."""
    ctypes.windll.user32.SetWindowPos(wintypes.HWND(hwnd), wintypes.HWND(-1), 0, 0, 0, 0,
                                      0x0001 | 0x0002 | 0x0010)  # NOSIZE | NOMOVE | NOACTIVATE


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
