"""Acrescenta (ou remove, com --remover) os hooks do claudinho em ~/.claude/settings.json.

Não mexe em nenhum outro hook: só entra e sai o que aponta para o hook.py do claudinho
(src/hook.py, ou o caminho antigo na raiz). Faz backup antes.
"""

import json
import shutil
import sys
import time
from pathlib import Path

CONFIG = Path.home() / ".claude" / "settings.json"
HOOK = Path(__file__).resolve().parent.parent / "src" / "hook.py"
NOSSOS = ("claudinho/hook.py", "claudinho/src/hook.py")   # o da raiz é o caminho de antes de 05/11/2026
PYTHON = Path(getattr(sys, "_base_executable", sys.executable))   # o do sistema: o hook só usa stdlib
EVENTOS = {                        # evento -> matcher (None = todos)
    "UserPromptSubmit": None,
    "PostToolUse": None,
    "PostToolUseFailure": None,
    "PermissionRequest": None,
    "Notification": None,
    "PreToolUse": "AskUserQuestion",
    "Stop": None,
    "SessionStart": None,
    "PreCompact": None,
    "SessionEnd": None,
}


def comando():
    return f'"{PYTHON.as_posix()}" -I "{HOOK.as_posix()}"'


def eh_nosso(grupo):
    return any(n in str(h.get("command", "")) for h in grupo.get("hooks", []) for n in NOSSOS)


def aplicar(config, instalar):
    """Devolve a config com os hooks do claudinho removidos e, se instalar, acrescentados de novo."""
    hooks = config.setdefault("hooks", {})
    for evento in list(hooks):
        hooks[evento] = [g for g in hooks[evento] if not eh_nosso(g)]
        if not hooks[evento]:
            del hooks[evento]
    if instalar:
        for evento, matcher in EVENTOS.items():
            grupo = {"hooks": [{"type": "command", "command": comando(), "timeout": 5}]}
            if matcher:
                grupo = {"matcher": matcher, **grupo}
            hooks.setdefault(evento, []).append(grupo)
    return config


def main():
    instalar = "--remover" not in sys.argv
    config = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    if CONFIG.exists():
        backup = CONFIG.with_name(f"settings.json.bak-claudinho-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(CONFIG, backup)
        print(f"backup: {backup}")
    CONFIG.write_text(json.dumps(aplicar(config, instalar), ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(("instalado: " + comando()) if instalar else "hooks do claudinho removidos")


if __name__ == "__main__":
    main()
