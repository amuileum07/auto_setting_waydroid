#!/usr/bin/env bash
# ==============================================================================
# Waydroid & Environment Clean Uninstaller
# Safely removes containers, images, settings, shortcuts, and packages
# ==============================================================================
set -e

usage() {
    cat <<'EOF'
Usage: ./uninstall.sh [-y|--yes]
  -y, --yes  Confirm removal of Waydroid, its images, and Android data.
             Run without prompts. Requires sudo access upfront.
  -h, --help Show this help.
EOF
}

assume_yes=false
for option in "$@"; do
    case "$option" in
        -y|--yes) assume_yes=true ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $option. See --help." >&2; exit 2 ;;
    esac
done

echo "=========================================================="
echo " ⚠️  Waydroid 환경 완전 삭제 및 초기화 (Uninstaller)"
echo "=========================================================="
echo "이 스크립트는 Waydroid 이미지, 안드로이드 앱과 데이터, 설정 및 바로가기를 삭제합니다."
sudo_cmd=(sudo)
apt_cmd=(sudo apt-get)
if "$assume_yes"; then
    sudo_cmd+=(-n)
    if ! "${sudo_cmd[@]}" -v; then
        echo "Run 'sudo -v' before unattended removal or use a session with non-interactive sudo access." >&2
        exit 1
    fi
    apt_cmd=("${sudo_cmd[@]}" env DEBIAN_FRONTEND=noninteractive apt-get -o Dpkg::Options::=--force-confold)
    exec </dev/null
elif ! read -r -p "정말 진행하시겠습니까? [y/N] " answer || [[ ! "$answer" =~ ^([Yy]|[Yy][Ee][Ss])$ ]]; then
    echo "취소되었습니다."
    exit 0
fi

echo ""
echo "🛑 [1/4] 실행 중인 Waydroid 세션 및 서비스 중지 중..."
waydroid session stop 2>/dev/null || true
"${sudo_cmd[@]}" systemctl stop waydroid-container 2>/dev/null || true
"${sudo_cmd[@]}" systemctl disable waydroid-container 2>/dev/null || true

echo "🗑️ [2/4] 컨테이너 데이터 및 이미지 삭제 중..."
waydroid_data="${HOME}/.local/share/waydroid"
shared_downloads="${waydroid_data}/data/media/0/Download"
# Deleting a mounted Download directory would also delete the host's shared files.
if mountpoint -q -- "$shared_downloads"; then
    if ! "${sudo_cmd[@]}" umount -- "$shared_downloads" || mountpoint -q -- "$shared_downloads"; then
        echo "Could not unmount the shared Downloads folder. Removal stopped before deleting any files." >&2
        exit 1
    fi
fi
"${sudo_cmd[@]}" rm -rf --one-file-system -- /var/lib/waydroid /var/lib/lxc/waydroid "$waydroid_data"
rm -rf --one-file-system -- "${HOME}/.config/waydroid"
rm -f -- "${HOME}/.config/waydroid_settings.json"

echo "🧹 [3/4] 바탕화면 및 메뉴 바로가기 제거 중..."
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "${HOME}/Desktop")"
[ ! -d "$DESKTOP_DIR" ] && [ -d "${HOME}/바탕화면" ] && DESKTOP_DIR="${HOME}/바탕화면"

rm -f "${DESKTOP_DIR}/Waydroid.desktop" 2>/dev/null || true
rm -f "${DESKTOP_DIR}/Waydroid-Settings.desktop" 2>/dev/null || true
rm -f "${HOME}/.local/share/applications/waydroid-weston.desktop" 2>/dev/null || true
rm -f "${HOME}/.local/share/applications/waydroid-settings.desktop" 2>/dev/null || true

echo "📦 [4/4] Waydroid 패키지 제거 중..."
"${apt_cmd[@]}" remove --purge -y waydroid
"${apt_cmd[@]}" autoremove -y
echo ""
echo "=========================================================="
echo " ✅ Waydroid가 시스템에서 깨끗하게 제거되었습니다."
echo "=========================================================="
