# Instala o claudinho nesta máquina: ambiente Python, dependências, config.json e hooks do Claude Code.
# Uso (na pasta do projeto):  powershell -ExecutionPolicy Bypass -File scripts\instalar.ps1
# Pode rodar de novo à vontade: não apaga nada seu.
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw "Python não encontrado. Instale o Python 3.10 ou mais novo em python.org (marque 'py launcher')."
}
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Criando o ambiente (.venv)..."
    py -3 -m venv .venv
}
Write-Host "Instalando dependências..."
& .\.venv\Scripts\python.exe -m pip install --quiet --upgrade pip
& .\.venv\Scripts\python.exe -m pip install --quiet -r requirements.txt

if (-not (Test-Path "config.json")) {
    Copy-Item "config.example.json" "config.json"
    Write-Host "config.json criado a partir do exemplo (edite à vontade)."
}

Write-Host "Ligando os hooks no ~/.claude/settings.json (com backup)..."
& .\.venv\Scripts\python.exe scripts\instalar_hooks.py

Write-Host ""
Write-Host "Pronto. Reinicie as sessões do Claude Code que já estavam abertas."
Write-Host "Abrir o mascote:  .\.venv\Scripts\pythonw.exe src\app.py"
Write-Host "Para abrir sozinho com o Windows: botão direito no mascote > Iniciar com o Windows."
