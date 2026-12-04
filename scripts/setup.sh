#!/usr/bin/env bash
# Claude Code 설정 복원 스크립트 (Git Bash / WSL / macOS / Linux)
# 사용법: bash scripts/setup.sh   (repo 어디서 실행해도 무방)

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"
CONFIG_DIR="$REPO_DIR/config"
CLAUDE_DIR="$HOME/.claude"

# ──────────────────────────────────────────────
# 0. OS 감지
# ──────────────────────────────────────────────
detect_os() {
  if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "cygwin" || -n "$WINDIR" ]]; then
    echo "windows"
  elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "macos"
  elif grep -qi microsoft /proc/version 2>/dev/null; then
    echo "wsl"
  else
    echo "linux"
  fi
}
OS="$(detect_os)"

echo "=== Claude Code Setup ==="
echo "감지된 OS   : $OS"
echo "설정 디렉토리: $CLAUDE_DIR"
echo ""

# ──────────────────────────────────────────────
# 1. 필수 디렉토리 생성
# ──────────────────────────────────────────────
mkdir -p "$CLAUDE_DIR" "$CLAUDE_DIR/plugins" "$CLAUDE_DIR/skills" "$CLAUDE_DIR/agents"

# ──────────────────────────────────────────────
# 2. 설정 파일 복사 (config/ → ~/.claude/)
# ──────────────────────────────────────────────
echo "[1/5] 설정 파일 복사..."

# settings.json 렌더링 — OS별 보정
#  - windows : YOUR_USERNAME → 실제 사용자명
#  - 그 외   : statusline 경로를 $HOME 기준으로 치환하고,
#              Windows 전용 env 인 CLAUDE_CODE_GIT_BASH_PATH 줄을 제거
#              (config/settings.json 에서 해당 키는 env 블록의 첫 항목이므로
#               줄 삭제만으로 JSON 이 유효하게 유지됨)
render_settings() {
  local out="$1"
  if [[ "$OS" == "windows" ]]; then
    sed "s/YOUR_USERNAME/$(whoami)/g" "$CONFIG_DIR/settings.json" > "$out"
  else
    sed -e "s|/c/Users/YOUR_USERNAME|$HOME|g" \
        -e "/CLAUDE_CODE_GIT_BASH_PATH/d" \
        "$CONFIG_DIR/settings.json" > "$out"
  fi
}

if [ -f "$CLAUDE_DIR/settings.json" ]; then
  echo "  ⚠ settings.json 이 이미 존재합니다. 덮어쓰시겠습니까? (y/N)"
  read -r answer
  if [[ "$answer" =~ ^[Yy]$ ]]; then
    render_settings "$CLAUDE_DIR/settings.json"
    echo "  ✓ settings.json 덮어씀"
  fi
else
  render_settings "$CLAUDE_DIR/settings.json"
  echo "  ✓ settings.json 복사 완료"
fi

# settings.local.json (템플릿에서 생성)
if [ ! -f "$CLAUDE_DIR/settings.local.json" ]; then
  cp "$CONFIG_DIR/settings.local.json.template" "$CLAUDE_DIR/settings.local.json"
  echo "  ✓ settings.local.json 생성 완료 (템플릿에서)"
else
  echo "  - settings.local.json 은 이미 존재하므로 건너뜀"
fi

# statusline-bash.sh
cp "$CONFIG_DIR/statusline-bash.sh" "$CLAUDE_DIR/statusline-bash.sh"
chmod +x "$CLAUDE_DIR/statusline-bash.sh"
echo "  ✓ statusline-bash.sh 복사 완료"

# CLAUDE.md
if [ ! -f "$CLAUDE_DIR/CLAUDE.md" ]; then
  cp "$CONFIG_DIR/CLAUDE.md" "$CLAUDE_DIR/CLAUDE.md"
  echo "  ✓ CLAUDE.md 복사 완료"
else
  echo "  - CLAUDE.md 는 이미 존재하므로 건너뜀"
fi

# ──────────────────────────────────────────────
# 3. 사용자 스킬 복사 (config/skills → ~/.claude/skills)
# ──────────────────────────────────────────────
echo "[2/5] 사용자 스킬 복사..."
cp -r "$CONFIG_DIR/skills/"* "$CLAUDE_DIR/skills/"
echo "  ✓ skills/ → $CLAUDE_DIR/skills (직접 관리 7종 + Aside 1종 + pup 제공 dd-* 11종)"

# 구 사본 정리 (1회성): dadeumi 는 v2026.10.14 부터 플러그인(dadeumi@dadeumi)으로 설치한다.
# 예전 setup 이 복사해 둔 사본이 남아 있으면 스킬이 두 벌(dadeumi, dadeumi:dadeumi)로 잡히므로 그 경로 하나만 지운다.
if [ -d "$CLAUDE_DIR/skills/dadeumi" ]; then
  rm -rf "$CLAUDE_DIR/skills/dadeumi"
  echo "  ✓ 구 사본 삭제: $CLAUDE_DIR/skills/dadeumi (이제 플러그인 dadeumi@dadeumi 로 설치)"
fi

if [ -d "$CONFIG_DIR/agents" ]; then
  cp -r "$CONFIG_DIR/agents/"* "$CLAUDE_DIR/agents/"
  echo "  ✓ agents/ → $CLAUDE_DIR/agents (직접 관리 adversarial-reviewer 1종 + pup 제공 Datadog 도메인 48종)"
fi

# hooks (config/scripts/hooks, config/scripts/lib → ~/.claude/scripts/)
if [ -d "$CONFIG_DIR/scripts/hooks" ]; then
  mkdir -p "$CLAUDE_DIR/scripts/hooks" "$CLAUDE_DIR/scripts/lib"
  cp -r "$CONFIG_DIR/scripts/hooks/"* "$CLAUDE_DIR/scripts/hooks/"
  cp -r "$CONFIG_DIR/scripts/lib/"* "$CLAUDE_DIR/scripts/lib/"
  echo "  ✓ scripts/hooks, scripts/lib → $CLAUDE_DIR/scripts (settings.json의 hooks 절이 이 스크립트를 참조)"
fi

# ──────────────────────────────────────────────
# 4. Claude Desktop 설정 복사 (desktop/ → OS별 경로)
# ──────────────────────────────────────────────
echo "[3/5] Claude Desktop 설정 복사..."

copy_desktop_config() {
  local dest_dir="$1"
  mkdir -p "$dest_dir"
  sed "s/YOUR_USERNAME/$(whoami)/g" "$REPO_DIR/desktop/claude_desktop_config.json" \
    > "$dest_dir/claude_desktop_config.json"
  echo "  ✓ claude_desktop_config.json → $dest_dir"
}

case "$OS" in
  windows) copy_desktop_config "$APPDATA/Claude" ;;
  macos)   copy_desktop_config "$HOME/Library/Application Support/Claude" ;;
  linux)   copy_desktop_config "$HOME/.config/Claude" ;;
  wsl)
    echo "  - WSL: Claude Desktop 은 Windows 호스트에서 실행됩니다."
    echo "    호스트 PowerShell 에서 scripts/setup.ps1 을 실행하거나,"
    echo "    desktop/claude_desktop_config.json 을 %APPDATA%\\Claude\\ 에 직접 복사하세요."
    ;;
esac

# ──────────────────────────────────────────────
# 5. 커스텀 마켓플레이스 등록 + 플러그인 설치
# ──────────────────────────────────────────────
echo "[4/5] 커스텀 마켓플레이스 등록..."

if ! command -v claude &>/dev/null; then
  echo "  ⚠ claude CLI 가 PATH에 없습니다. 마켓플레이스/플러그인 설치를 건너뜁니다."
  echo "    Claude Code 설치 후 다시 실행하거나, README 의 수동 설치 명령을 실행하세요."
  SKIP_PLUGINS=1
fi

if [ -z "$SKIP_PLUGINS" ]; then
  # 실사용 마켓플레이스 — `claude plugin marketplace add <source>` (인자 하나)
  # anthropic-plugin-directory 는 내장. claude-plugins-official 은 Claude Code를
  # 한 번도 실행하지 않은 상태에서는 등록돼 있지 않으므로 명시적으로 추가한다.
  # jelly-harness(superpowers 개인 포크)는 로컬 클론을 마켓플레이스로 쓴다.
  # GitHub 주소로 설치하면 매니페스트 버전이 바뀔 때까지 첫 복사본을 계속 써서 포크 수정이 반영되지 않는다.
  JELLY_DIR="$HOME/jelly-harness"
  [ -d "$JELLY_DIR/.git" ] || git clone -q https://github.com/jelitz/jelly-harness.git "$JELLY_DIR"
  # 이름이 같은 superpowers 둘이 켜지면 한쪽 훅만 등록되므로 원본 설치본을 지운다
  claude plugin uninstall superpowers@superpowers-marketplace >/dev/null 2>&1 || true
  claude plugin marketplace remove superpowers-marketplace >/dev/null 2>&1 || true

  MARKETPLACES=(
    "anthropics/claude-plugins-official"
    "anthropics/skills"
    "openai/codex-plugin-cc"
    "https://github.com/fivetaku/gptaku_plugins.git"
    "$JELLY_DIR"
  )
  # 등록만 해둔 옵션 마켓플레이스 (필요 시 주석 해제)
  # MARKETPLACES+=(
  #   "nextlevelbuilder/ui-ux-pro-max-skill"
  #   "google-labs-code/stitch-skills"
  #   "benjaminjackson/exa-skills"
  #   "gupsammy/claudest"
  #   "affaan-m/everything-claude-code"
  #   "vercel-labs/agent-browser"
  #   "anthropics/financial-services"
  # )
  for src in "${MARKETPLACES[@]}"; do
    if claude plugin marketplace add "$src" >/dev/null 2>&1; then
      echo "  ✓ $src"
    else
      echo "  - $src (이미 등록됐거나 실패 — claude plugin marketplace list 로 확인)"
    fi
  done

  echo "[5/5] 플러그인 설치..."

  # 활성 플러그인만 설치 (비활성 기록은 plugins/installed_plugins.json 참고)
  PLUGINS=(
    "codex@openai-codex"
    "context7@claude-plugins-official"
    "playwright@claude-plugins-official"
    "document-skills@anthropic-agent-skills"
    "cloudflare@claude-plugins-official"
    "claude-md-management@claude-plugins-official"
    "sentry@claude-plugins-official"
    "typescript-lsp@claude-plugins-official"
    "pyright-lsp@claude-plugins-official"
    "insane-search@gptaku-plugins"
    "firecrawl@anthropic-plugin-directory"
    "jelly-harness@jelly-harness"
  )

  for plugin in "${PLUGINS[@]}"; do
    claude plugin install "$plugin" 2>/dev/null && echo "  ✓ $plugin" || echo "  - $plugin (이미 설치됨 또는 오류)"
  done
fi

# ──────────────────────────────────────────────
# 완료
# ──────────────────────────────────────────────
echo ""
echo "완료!"
echo ""
echo "다음 단계:"
if [[ "$OS" == "windows" ]]; then
  echo "  1. settings.json 의 CLAUDE_CODE_GIT_BASH_PATH 경로 확인 (Git Bash 실제 설치 경로)"
else
  echo "  1. statusline 경로가 \$HOME 기준으로 적용되었는지 확인 (~/.claude/settings.json)"
fi
echo "  2. Claude Desktop 의 localAgentModeTrustedFolders 를 실제 작업 폴더로 변경"
echo "  3. Claude Code 재시작"
