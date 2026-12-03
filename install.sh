#!/usr/bin/env bash
# ==============================================================================
# Waydroid & Android Environment All-in-One Setup Script
# Works on Linux Mint / Ubuntu / Debian (x86_64)
# ==============================================================================
set -eo pipefail

usage() {
    cat <<'EOF'
Usage: ./install.sh [-y|--yes] [--image VANILLA|GAPPS]
  -y, --yes  Confirm setup and run without prompts. Requires sudo access upfront.
  --image    Select the image for a fresh installation (default: VANILLA).
  -h, --help Show this help.
EOF
}

assume_yes=false
image_type=VANILLA
while (( $# )); do
    case "$1" in
        -y|--yes) assume_yes=true ;;
        --image)
            case "${2:-}" in
                VANILLA|GAPPS) image_type="$2"; shift ;;
                *) echo "--image requires VANILLA or GAPPS." >&2; exit 2 ;;
            esac
            ;;
        -h|--help) usage; exit 0 ;;
        *) echo "Unknown option: $1. See --help." >&2; exit 2 ;;
    esac
    shift
done

sudo_cmd=(sudo)
apt_cmd=(sudo apt-get)
if "$assume_yes"; then
    sudo_cmd+=(-n)
    if ! "${sudo_cmd[@]}" -v; then
        echo "Run 'sudo -v' before unattended setup or use a session with non-interactive sudo access." >&2
        exit 1
    fi
    apt_cmd=("${sudo_cmd[@]}" env DEBIAN_FRONTEND=noninteractive apt-get -o Dpkg::Options::=--force-confold)
    export GIT_TERMINAL_PROMPT=0 PIP_NO_INPUT=1
    exec </dev/null
else
    echo "Setup installs packages and changes host firewall and IP forwarding settings."
    if ! read -r -p "Continue with Waydroid setup? [y/N] " answer || [[ ! "$answer" =~ ^([Yy]|[Yy][Ee][Ss])$ ]]; then
        echo "Setup canceled."
        exit 0
    fi
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================================="
echo " Starting the Waydroid environment automatic installation"
echo "=========================================================="

# 1. 필수 시스템 패키지 설치
echo ""
echo " [1/7] Installing essential packages, GUI libraries, and Weston..."
"${apt_cmd[@]}" update
"${apt_cmd[@]}" install -y curl ca-certificates lxc weston python3 python3-venv python3-tk git iptables

# 2. Waydroid 공식 저장소 추가 및 설치
echo ""
echo " [2/7] Waydroid installation verification and in progress..."
if ! command -v waydroid &> /dev/null; then
    curl -fsSL https://repo.waydro.id | "${sudo_cmd[@]}" bash
    "${apt_cmd[@]}" install -y waydroid
else
    echo "  -> Waydroid is already installed."
fi

# 3. 네트워크 및 UFW 방화벽 자동 설정
echo ""
echo " [3/7] Configuring Network Forwarding and Firewall (UFW) automatically..."
if [ -f /etc/default/ufw ]; then
    "${sudo_cmd[@]}" sed -i 's/DEFAULT_FORWARD_POLICY="DROP"/DEFAULT_FORWARD_POLICY="ACCEPT"/g' /etc/default/ufw
fi
"${sudo_cmd[@]}" ufw route allow in on waydroid0 2>/dev/null || true
"${sudo_cmd[@]}" ufw route allow out on waydroid0 2>/dev/null || true
"${sudo_cmd[@]}" ufw allow in on waydroid0 2>/dev/null || true
"${sudo_cmd[@]}" ufw allow out on waydroid0 2>/dev/null || true
"${sudo_cmd[@]}" ufw reload 2>/dev/null || true
"${sudo_cmd[@]}" iptables -P FORWARD ACCEPT 2>/dev/null || true
"${sudo_cmd[@]}" sysctl -w net.ipv4.ip_forward=1 > /dev/null

# 4. Waydroid 이미지 초기화 및 컨테이너 시작
echo ""
echo " [4/7] Initializing Waydroid image and starting service..."
if [[ -f /var/lib/waydroid/waydroid.cfg && -d /var/lib/waydroid/rootfs ]]; then
    echo "  -> Keeping the existing Waydroid installation and image."
else
    echo "  -> Downloading the Waydroid ${image_type} image (this may take some time)..."
    "${sudo_cmd[@]}" waydroid init -s "$image_type"
fi

"${sudo_cmd[@]}" systemctl enable --now waydroid-container

# 5. DNS 및 가상 WiFi 속성 등록
echo ""
echo " [5/7] Setting up Fake Wi-Fi and Google DNS..."
waydroid prop set persist.waydroid.fake_wifi "*" 2>/dev/null || true
waydroid prop set persist.waydroid.dns 8.8.8.8 2>/dev/null || true
waydroid prop set persist.waydroid.dns2 1.1.1.1 2>/dev/null || true

# 6. ARM 번역 레이어 (libndk / libhoudini) + Widevine DRM 자동 설치
echo ""
echo " [6/7] Installing ARM Translation layer compatible with CPU architecture..."
if [ ! -d "${SCRIPT_DIR}/waydroid_script" ]; then
    git clone https://github.com/casualsnek/waydroid_script "${SCRIPT_DIR}/waydroid_script"
fi

if [ ! -d "${SCRIPT_DIR}/waydroid_script/venv" ]; then
    python3 -m venv "${SCRIPT_DIR}/waydroid_script/venv"
fi

"${SCRIPT_DIR}/waydroid_script/venv/bin/pip" install -q -r "${SCRIPT_DIR}/waydroid_script/requirements.txt"

# CPU 판별 (AMD: libndk, Intel: libhoudini or libndk)
CPU_VENDOR="$(grep -m1 "vendor_id" /proc/cpuinfo | awk '{print $3}')"
if [[ "$CPU_VENDOR" =~ "AuthenticAMD" ]]; then
    echo "  -> AMD CPU Detected: Install libndk and widevine"
    "${sudo_cmd[@]}" "${SCRIPT_DIR}/waydroid_script/venv/bin/python3" "${SCRIPT_DIR}/waydroid_script/main.py" install libndk widevine
else
    echo "  -> Intel/Other CPUs Detected: Install libhoudini and widevine"
    "${sudo_cmd[@]}" "${SCRIPT_DIR}/waydroid_script/venv/bin/python3" "${SCRIPT_DIR}/waydroid_script/main.py" install libhoudini widevine || \
    "${sudo_cmd[@]}" "${SCRIPT_DIR}/waydroid_script/venv/bin/python3" "${SCRIPT_DIR}/waydroid_script/main.py" install libndk widevine
fi

# 7. Aurora Store 최신 APK 다운로드 및 바로가기 생성
echo ""
echo " [7/7] Downloading Aurora Store and adding desktop shortcut.."
if [ ! -f "${SCRIPT_DIR}/AuroraStore.apk" ]; then
    curl -sL "https://auroraoss.com/downloads/AuroraStore/Release/preload/AuroraStore-preload-4.7.5.apk" -o "${SCRIPT_DIR}/AuroraStore.apk" || true
fi

chmod +x "${SCRIPT_DIR}/create_desktop_shortcut.sh"
chmod +x "${SCRIPT_DIR}/run_waydroid.sh"
chmod +x "${SCRIPT_DIR}/install_apk.sh"
chmod +x "${SCRIPT_DIR}/waydroid_gui.py"
chmod +x "${SCRIPT_DIR}/uninstall.sh"
"${SCRIPT_DIR}/create_desktop_shortcut.sh"

echo ""
echo "=========================================================="
echo " All installation and optimization are complete!"
echo "=========================================================="
echo "1. [Waydroid Settings Manager] You can easily set the resolution and keyboard using shortcuts."
echo "2. [Waydroid (Android)] You can launch the Android environment directly via a shortcut."
echo "3. You can install the apps and Gboard you want from the Aurora Store."
echo "=========================================================="
