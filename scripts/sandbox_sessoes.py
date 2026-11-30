"""Sessões de mentira para o sandbox: eventos do hook aplicados com o próprio `hook.processar`.

Só escreve na pasta que receber (a temporária do sandbox).
"""

from hook import processar

ESTADOS = {"ocioso": "ocioso", "trabalhando": "trabalhando", "pronto": "pronto", "atencao": "precisa de você"}
# reação -> (evento, ferramenta, tool_input, tool_response)
REACOES = {
    "teste_ok": ("PostToolUse", "Bash", {"command": "pytest -q"}, {"stdout": "5 passed"}),
    "teste_falhou": ("PostToolUse", "Bash", {"command": "pytest -q"}, {"stdout": "1 failed"}),
    "commit": ("PostToolUse", "Bash", {"command": "git commit -m teste"}, {"stdout": "[main 1a2b3c] teste"}),
    "push": ("PostToolUse", "Bash", {"command": "git push"}, {"stdout": ""}),
    "erro": ("PostToolUseFailure", "Bash", {"command": "ls nada"}, {}),
}


class SessoesFalsas:
    def __init__(self, pasta_sessoes, relogio):
        self.pasta, self.relogio = pasta_sessoes, relogio
        self.ids = [f"sandbox-{i}" for i in range(4)]
        self.ultimo = None                           # (estado, n, ferramenta) do último definir

    def _evento(self, i, evento, agora, **dados):
        processar({"session_id": self.ids[i], "hook_event_name": evento, "cwd": f"projeto-{i + 1}", **dados},
                  self.pasta, agora)

    def definir(self, estado, n=1, ferramenta=""):
        """`n` sessões; a 0 fica no estado pedido (e é a mais recente), as outras trabalhando."""
        self.ultimo = (estado, n, ferramenta)
        if estado == "ocioso":
            n = 0
        for i in reversed(range(n)):
            agora = self.relogio() - 0.01 * i
            if not (self.pasta / f"{self.ids[i]}.json").exists():
                self._evento(i, "UserPromptSubmit", agora)          # marca o início da tarefa
            if i:
                self._evento(i, "PostToolUse", agora, tool_name="Edit")
            elif estado == "pronto":
                self._evento(i, "Stop", agora, last_assistant_message="pronto (sandbox)")
            elif estado == "atencao":
                self._evento(i, "PermissionRequest", agora, tool_name=ferramenta or "Bash",
                             tool_input={"command": "rm -rf build"})
            elif ferramenta:
                self._evento(i, "PostToolUse", agora, tool_name=ferramenta)
            else:
                self._evento(i, "UserPromptSubmit", agora)
        for i in range(n, len(self.ids)):
            self._evento(i, "SessionEnd", self.relogio())

    def reagir(self, tipo):
        """Dispara a reação na sessão 0 e volta ao estado escolhido (o hook guarda a reação)."""
        evento, ferramenta, entrada, resposta = REACOES[tipo]
        self._evento(0, evento, self.relogio(), tool_name=ferramenta, tool_input=entrada, tool_response=resposta)
        if self.ultimo and self.ultimo[0] != "ocioso":       # ocioso apagaria a sessão e a reação junto
            self.definir(*self.ultimo)

    def subagente(self):
        self._evento(0, "PostToolUse", self.relogio(), agent_id="sandbox-agente")
