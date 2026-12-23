#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${1:-$HOME/Genealogia_MCP}"
echo "=== Instalacja srodowiska MCP do genealogii w: $INSTALL_DIR ==="

mkdir -p "$INSTALL_DIR/swa_pobrane" "$INSTALL_DIR/cache_polish_archives" "$INSTALL_DIR/projekty"

VENV_DIR="$INSTALL_DIR/venv"
if [ ! -d "$VENV_DIR" ]; then
  echo "Tworzenie srodowiska wirtualnego Python..."
  python3 -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install polish-archives-mcp familysearch-mcp genealogy-mcp pillow beautifulsoup4 pymupdf

echo ""
echo "=== GOTOWE ==="
echo "Zainstalowane pliki wykonywalne:"
echo "  $VENV_DIR/bin/polish-archives-mcp"
echo "  $VENV_DIR/bin/familysearch-mcp"
echo "  $VENV_DIR/bin/genealogy-mcp"
echo ""
echo "Kolejny krok (wybierz swoje narzedzie, podmien sciezki na $INSTALL_DIR i e-mail w POLISH_ARCHIVES_CONTACT):"
echo "  - Google Antigravity: edytuj ~/.gemini/config/mcp_config.json (wzor: konfiguracja_mcp/mcp_config.antigravity.example.json)"
echo "  - OpenAI Codex:       edytuj ~/.codex/config.toml (wzor: konfiguracja_mcp/config.codex.example.toml)"
