param(
    [string]$InstallDir = "C:\Genealogia_MCP"
)

$ErrorActionPreference = "Stop"

Write-Host "=== Instalacja srodowiska MCP do genealogii w: $InstallDir ===" -ForegroundColor Cyan

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
New-Item -ItemType Directory -Force -Path "$InstallDir\swa_pobrane" | Out-Null
New-Item -ItemType Directory -Force -Path "$InstallDir\cache_polish_archives" | Out-Null
New-Item -ItemType Directory -Force -Path "$InstallDir\projekty" | Out-Null

$VenvDir = Join-Path $InstallDir "venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "Tworzenie srodowiska wirtualnego Python..."
    python -m venv $VenvDir
}

$PipExe = Join-Path $VenvDir "Scripts\pip.exe"
Write-Host "Aktualizacja pip i instalacja serwerow MCP oraz bibliotek pomocniczych..."
& $PipExe install --upgrade pip
& $PipExe install polish-archives-mcp familysearch-mcp genealogy-mcp pillow beautifulsoup4 pymupdf

Write-Host ""
Write-Host "=== GOTOWE ===" -ForegroundColor Green
Write-Host "Zainstalowane pliki wykonywalne:"
Write-Host "  $VenvDir\Scripts\polish-archives-mcp.exe"
Write-Host "  $VenvDir\Scripts\familysearch-mcp.exe"
Write-Host "  $VenvDir\Scripts\genealogy-mcp.exe"
Write-Host ""
Write-Host "Kolejny krok (wybierz swoje narzedzie i podmien e-mail w POLISH_ARCHIVES_CONTACT):"
Write-Host "  - Google Antigravity: skopiuj konfiguracje z konfiguracja_mcp\mcp_config.antigravity.example.json do $env:USERPROFILE\.gemini\config\mcp_config.json"
Write-Host "  - OpenAI Codex:       skopiuj konfiguracje z konfiguracja_mcp\config.codex.example.toml do $env:USERPROFILE\.codex\config.toml"
Write-Host "  (Jesli uzyles innego -InstallDir niz C:\Genealogia_MCP, zaktualizuj sciezki w pliku konfiguracji.)"
