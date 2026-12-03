# Waydroid 자동 설정 및 관리 매니저 🚀

[English README](README.md) | **한국어**

Linux Mint (Cinnamon / X11) 및 Ubuntu / Debian 환경에서 **Waydroid**(안드로이드 컨테이너)를 원클릭으로 설치하고, **8개 국어 지원 GUI 설정 매니저**, **ARM Translation(libndk/libhoudini)**, **방화벽(UFW) 네트워크 해결**, **Aurora Store**, **다운로드 폴더 공유**, **바탕화면 바로가기 아이콘 생성**까지 완전히 자동화해 주는 올인원 패키지입니다.

---

## ✨ 주요 기능

* 🖥️ **GUI 환경설정 매니저 (`waydroid_gui.py`)**:
  * **8개 언어 즉시 전환 지원**: English (기본), 한국어, 日本語 (일본어), 中文 (중국어), Español (스페인어), Deutsch (독일어), Français (프랑스어), Italiano (이탈리아어).
  * **창 크기/해상도 원클릭 프리셋**: 스마트폰(600×1024), 태블릿 세로(800×1200), 태블릿 가로(1200×800), 전체화면, 사용자 정의 해상도.
  * **Gboard 및 한글/다국어 입력 도우미**: 기본 키보드 원클릭 활성화 및 노트북 키보드 `Shift + Space` 한/영 전환 지원.
  * **호스트 ↔ 안드로이드 파일 공유**: `~/Downloads` 폴더를 안드로이드(`/sdcard/Download`)와 자동 연동.
  * **네트워크 자동 점검 및 수정**: UFW 방화벽 차단 및 DNS 이슈 원클릭 복구.
  * **속성** 탭에서 Waydroid 동작을 조정할 수 있습니다. **네트워크 및 도구** 탭에서는 Google Play 기기 ID 추출과 진단 리포트 저장을 지원합니다.
* ⚡ **자동 설치 스크립트**(`install.sh`)로 Waydroid와 ARM 번역 레이어를 설치하고 바로가기를 만들 수 있습니다. 무인 설치도 지원합니다.
* 🧹 **삭제 스크립트**(`uninstall.sh`)는 Waydroid 이미지, 안드로이드 앱 데이터, 설정 및 바로가기를 제거합니다.

---

## ⚡ 빠른 시작

Linux 터미널을 일반 사용자 계정으로 열고 실행하세요.

```bash
git clone https://github.com/amuileum07/auto_setting_waydroid.git
cd auto_setting_waydroid
./install.sh
```

설치 스크립트는 패키지를 설치하고 방화벽과 IP 포워딩 설정을 바꾸기 전에 확인합니다. 자동으로 동의하려면 같은 터미널에서 먼저 sudo 인증을 하세요.

```bash
sudo -v
./install.sh --yes
```

신규 설치의 기본 이미지는 VANILLA입니다. 처음부터 Google 앱을 포함하려면 `./install.sh --image GAPPS`를 실행하세요. `-y`와 함께 사용할 수 있습니다.

---

## 📂 파일 구성

| 파일 | 설명 |
| :--- | :--- |
| **`install.sh`** | 전체 환경(Waydroid, 방화벽, ARM 변환, 스토어, 바로가기) 원클릭 자동 설치 스크립트 |
| **`waydroid_gui.py`** | 8개 국어 지원 그래픽 환경설정 매니저 및 실행기 |
| **`waydroid_tools.py`** | 기기 ID 추출과 진단에 쓰이는 공용 모듈 및 터미널 명령 |
| **`run_waydroid.sh`** | X11/Wayland 환경을 자동 감지하여 안드로이드 창을 실행하는 범용 런처 |
| **`create_desktop_shortcut.sh`** | 바탕화면 및 시작 메뉴에 바로가기 아이콘 2종(메인/설정)을 생성하는 스크립트 |
| **`install_apk.sh`** | APK 파일을 Waydroid에 쉽게 설치해 주는 헬퍼 스크립트 |
| **`diagnose_and_fix_network.sh`** | UFW 방화벽 차단 및 DNS/Fake Wi-Fi 이슈 해결 스크립트 |
| **`uninstall.sh`** | Waydroid 및 관련 설정을 시스템에서 깨끗하게 제거하는 언인스톨러 |
| **`LICENSE`** | MIT License |

---

## 📖 사용 방법

### 1. 설정 매니저(GUI) 실행
* 바탕화면의 **`Waydroid Settings Manager`** 아이콘을 더블 클릭하여 실행합니다. (또는 `python3 waydroid_gui.py`)
* 원하는 해상도(스마트폰/태블릿)를 선택하고 바로 실행할 수 있습니다.

### 2. 안드로이드 앱 설치 (Aurora Store)
1. 안드로이드 화면을 아래에서 위로 쓸어 올려 **Aurora Store** 실행
2. 익명(Anonymous) 로그인 후 원하는 앱(전자책, 메신저 등) 검색 및 설치

### 3. 한글 및 다국어 입력 (Gboard)
1. Aurora Store에서 **`Gboard`** 설치
2. 설정 매니저(GUI)에서 **"Gboard를 기본 키보드로 활성화"** 클릭 (또는 안드로이드 설정에서 지정)
3. 노트북 키보드로 타이핑 시 **`Shift + Space`** 또는 **`한/영`** 키로 언어 전환

### 4. Waydroid 속성 조정

Waydroid를 실행한 뒤 **속성 → 현재 값 읽기**를 누르고 수정한 다음 **변경 적용**을 선택하세요. 멀티윈도우, 스크롤 반전, 유휴 시 절전, 빨강·파랑 교환, 가상 Wi-Fi 및 가상 터치를 설정할 수 있습니다. **시스템 기본값**을 선택하거나 패키지 입력란을 비우면 해당 속성을 초기화합니다. 일부 속성은 Waydroid 세션을 다시 시작하면 적용됩니다. [Waydroid 속성 문서](https://docs.waydro.id/usage/waydroid-prop-options)

### 5. Google Play 기기 등록

GAPPS 이미지에서 Play 스토어를 한 번 열고, 설정 매니저의 **네트워크 및 도구 → Google Play 기기 ID**를 누르세요. 관리자 인증을 한 뒤 Google 서비스 프레임워크 ID를 복사해 Google 등록 페이지에 입력하면 됩니다. [Waydroid 기기 등록 안내](https://docs.waydro.id/faq/google-play-certification)

터미널에서도 ID를 확인할 수 있습니다.

```bash
python3 waydroid_tools.py device-id
```

### 6. 문제 신고

**네트워크 및 도구 → 진단 리포트 저장**에서 Linux·Waydroid 버전, 컨테이너 및 세션 상태, 기본 네트워크 상태를 저장할 수 있습니다. 필요한 경우 최근 Waydroid 호스트 로그도 포함할 수 있습니다. 저장한 내용을 확인한 뒤 [GitHub 버그 이슈](https://github.com/amuileum07/auto_setting_waydroid/issues/new?template=bug_report.yml)에 첨부하세요.

```bash
python3 waydroid_tools.py report > waydroid-report.txt
# 최근 Waydroid 호스트 로그를 포함하려면 --include-logs를 추가하세요.
```

---

## 🗑️ 완전 삭제 (Uninstall)

Waydroid 이미지와 안드로이드 앱 데이터를 삭제하려면 아래 명령을 실행하고 확인에 응답하세요.

```bash
./uninstall.sh
```

무인 삭제는 같은 터미널에서 `sudo -v`를 실행한 뒤 `./uninstall.sh --yes`로 진행할 수 있습니다.

## 개발 검사

### ShellCheck

```bash
shellcheck -- *.sh
```

### Ruff

```bash
pipx run --spec ruff==0.17.6 ruff check .
```

### GitHub Actions

PR과 `main` 푸시마다 Ubuntu에서 ShellCheck, Ruff, Bash 구문 검사, 회귀 테스트가 실행됩니다. 로컬에서도 `python3 -m unittest discover -s tests -v`로 회귀 테스트를 실행할 수 있습니다.

---

## 📄 라이선스
이 프로젝트는 [MIT License](LICENSE)를 따릅니다.
