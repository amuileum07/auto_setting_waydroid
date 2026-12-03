#!/usr/bin/env python3
"""Waydroid Settings Manager (GUI).

A modern, multi-language settings manager and runner for Waydroid on Linux.
Supports X11 (via Weston) and Wayland, resolution presets, Gboard configuration,
and host-to-Android folder sharing.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tkinter as tk
import tkinter.font as tkfont
import webbrowser
from concurrent.futures import Future
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Thread
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Dict, Final, List, Optional, Tuple, TypeVar

import waydroid_tools

# Constants & Paths
SCRIPT_DIR: Final[Path] = Path(__file__).resolve().parent
CONFIG_DIR: Final[Path] = Path.home() / ".config"
CONFIG_PATH: Final[Path] = CONFIG_DIR / "waydroid_settings.json"
DEFAULT_SHARED_DIR: Final[Path] = Path.home() / "Downloads"
PROP_BOOL_VALUES = ("", "true", "false")
ToolResult = TypeVar("ToolResult")


class Language(str, Enum):
    """Supported UI Languages."""
    EN = "en"
    KO = "ko"
    JA = "ja"
    ZH = "zh"
    ES = "es"
    DE = "de"
    FR = "fr"
    IT = "it"


class WindowMode(str, Enum):
    """Waydroid Window Display Presets."""
    PHONE = "phone"
    TABLET_PORTRAIT = "tablet_portrait"
    TABLET_LANDSCAPE = "tablet_landscape"
    FULLSCREEN = "fullscreen"
    CUSTOM = "custom"


@dataclass
class AppConfig:
    """Waydroid Settings Configuration Data Model."""
    language: str = Language.EN.value
    mode: str = WindowMode.TABLET_PORTRAIT.value
    width: int = 800
    height: int = 1200
    dpi: int = 280
    share_downloads: bool = True
    shared_folder_path: str = str(DEFAULT_SHARED_DIR)
    custom_width: int = 1080
    custom_height: int = 1920

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> AppConfig:
        """Load configuration from JSON file with graceful fallback."""
        if not path.is_file():
            return cls()
        try:
            raw_data = json.loads(path.read_text(encoding="utf-8"))
            valid_fields = {field for field in cls.__dataclass_fields__}
            filtered = {k: v for k, v in raw_data.items() if k in valid_fields}
            return cls(**filtered)
        except (json.JSONDecodeError, OSError, TypeError):
            return cls()

    def save(self, path: Path = CONFIG_PATH) -> None:
        """Persist configuration to JSON file."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(asdict(self), indent=2, ensure_ascii=False),
                encoding="utf-8"
            )
        except OSError as err:
            print(f"Warning: Failed to save config: {err}", file=sys.stderr)


# Multi-Language Translation Catalog
TRANSLATIONS: Final[Dict[str, Dict[str, str]]] = {
    Language.EN.value: {
        "title": "Waydroid Settings Manager",
        "lang_label": "Language:",
        "btn_update": "Update",
        "tab_display": "Display & Window",
        "tab_input": "Keyboard & Input",
        "tab_storage": "Storage & Sharing",
        "tab_network": "Network & Tools",
        "tab_props": "Props",
        "props_help": "Read the current values while Waydroid is running. Empty package fields restore the defaults.",
        "prop_multi_windows": "Multi-window mode",
        "prop_reverse_scrolling": "Reverse scrolling",
        "prop_suspend": "Suspend when idle",
        "prop_invert_colors": "Swap red and blue",
        "prop_fake_wifi": "Fake Wi-Fi packages",
        "prop_fake_touch": "Fake touch packages",
        "prop_default": "System default",
        "prop_on": "On",
        "prop_off": "Off",
        "package_help": "Separate package names with commas. Wildcards (*) are supported. Each field accepts up to 91 characters.",
        "read_props": "Read Current Values",
        "apply_props": "Apply Changes",
        "props_applied": "Settings applied. Restart the Waydroid session for all changes to take effect.",
        "props_no_changes": "No settings changed.",
        "device_id": "Google Play Device ID",
        "start_waydroid": "Launch Waydroid and wait for Android to start.",
        "gsf_auth_failed": "Desktop authentication is unavailable or timed out. Try 'python3 waydroid_tools.py device-id' in a terminal.",
        "gsf_auth_canceled": "Administrator authentication was canceled.",
        "gsf_missing": "Install a Waydroid GAPPS image to use Google Play.",
        "gsf_pending": "Open Google Play in Waydroid and try again after it starts.",
        "gsf_read_error": "Unable to read the Google Services Framework ID. Check that Waydroid is running and has SQLite.",
        "gsf_register_help": "Copy the Google Services Framework ID and submit it on Google's registration page.",
        "copy_id": "Copy ID",
        "copied_id": "Copied",
        "open_registration": "Open Registration Page",
        "generate_report": "Save Diagnostic Report…",
        "include_logs": "Include recent Waydroid logs (review before sharing)",
        "report_saved": "Diagnostic report saved.",
        "tool_busy": "Working…",
        "window_presets": "Window Size Presets:",
        "preset_phone": "Phone Mode (600 x 1024)",
        "preset_tablet_p": "Tablet Portrait Mode (800 x 1200)",
        "preset_tablet_l": "Tablet Landscape Mode (1200 x 800)",
        "preset_fullscreen": "Fullscreen Mode",
        "preset_custom": "Custom Resolution",
        "width_label": "Width (px):",
        "height_label": "Height (px):",
        "dpi_label": "DPI Density:",
        "gboard_section": "Gboard (Google Keyboard) Configuration:",
        "gboard_desc": "Gboard provides smooth multilingual typing and physical keyboard language switching.",
        "btn_enable_gboard": "Set Gboard as Default Keyboard",
        "btn_open_ime_settings": "Open Android Keyboard Settings",
        "shortcut_tip": "Shortcut: Press [Shift + Space] or [Hangul] key to toggle language on physical keyboard.",
        "storage_section": "Host-Android Folder Sharing:",
        "storage_desc": "Automatically share a local computer folder with Android Download storage (/sdcard/Download).",
        "share_downloads_label": "Enable Folder Sharing with Android",
        "shared_folder_label": "Local Folder to Share:",
        "btn_browse": "Browse...",
        "btn_open_downloads": "Open Selected Folder",
        "network_section": "Network Diagnostics & Maintenance:",
        "btn_fix_network": "Fix UFW Firewall & Network",
        "btn_install_apk": "Install APK File...",
        "btn_stop_session": "Stop Waydroid",
        "btn_launch": "Launch Waydroid",
        "status_running": "Status: Running",
        "status_stopped": "Status: Stopped",
        "msg_saved": "Settings saved successfully.",
        "msg_apk_success": "APK installed successfully!",
        "msg_apk_fail": "Failed to install APK.",
        "msg_gboard_done": "Gboard has been configured as the default keyboard.",
        "msg_net_fixed": "Network configuration script executed.",
    },
    Language.KO.value: {
        "title": "Waydroid 환경설정 매니저",
        "lang_label": "언어 설정:",
        "btn_update": "업데이트",
        "tab_display": "디스플레이 및 창",
        "tab_input": "키보드 및 입력",
        "tab_storage": "저장공간 및 공유",
        "tab_network": "네트워크 및 도구",
        "tab_props": "속성",
        "props_help": "Waydroid가 실행 중일 때 현재 값을 읽어 주세요. 패키지 입력란을 비우면 기본 설정으로 돌아갑니다.",
        "prop_multi_windows": "멀티윈도우 모드",
        "prop_reverse_scrolling": "스크롤 방향 반전",
        "prop_suspend": "유휴 시 절전",
        "prop_invert_colors": "빨강과 파랑 바꾸기",
        "prop_fake_wifi": "가상 Wi-Fi 패키지",
        "prop_fake_touch": "가상 터치 패키지",
        "prop_default": "시스템 기본값",
        "prop_on": "켜기",
        "prop_off": "끄기",
        "package_help": "패키지 이름은 쉼표로 구분하며 와일드카드(*)를 쓸 수 있습니다. 입력란당 최대 91자입니다.",
        "read_props": "현재 값 읽기",
        "apply_props": "변경 적용",
        "props_applied": "설정을 적용했습니다. 모든 변경 사항을 반영하려면 Waydroid 세션을 다시 시작하세요.",
        "props_no_changes": "변경된 설정이 없습니다.",
        "device_id": "Google Play 기기 ID",
        "start_waydroid": "Waydroid를 실행하고 Android가 시작될 때까지 기다려 주세요.",
        "gsf_auth_failed": "관리자 인증 창을 사용할 수 없거나 시간이 초과됐습니다. 터미널에서 'python3 waydroid_tools.py device-id'를 실행해 보세요.",
        "gsf_auth_canceled": "관리자 인증이 취소됐습니다.",
        "gsf_missing": "Google Play를 사용하려면 Waydroid GAPPS 이미지가 필요합니다.",
        "gsf_pending": "Waydroid에서 Google Play를 열고 초기화가 끝난 뒤 다시 시도해 주세요.",
        "gsf_read_error": "Google 서비스 프레임워크 ID를 읽을 수 없습니다. Waydroid가 실행 중이고 SQLite가 있는지 확인해 주세요.",
        "gsf_register_help": "Google 서비스 프레임워크 ID를 복사해 Google의 기기 등록 페이지에 입력하세요.",
        "copy_id": "ID 복사",
        "copied_id": "복사됨",
        "open_registration": "등록 페이지 열기",
        "generate_report": "진단 리포트 저장…",
        "include_logs": "최근 Waydroid 로그 포함 (공유 전 확인)",
        "report_saved": "진단 리포트를 저장했습니다.",
        "tool_busy": "작업 중…",
        "window_presets": "창 크기 프리셋:",
        "preset_phone": "스마트폰 모드 (600 x 1024)",
        "preset_tablet_p": "태블릿 세로 모드 (800 x 1200)",
        "preset_tablet_l": "태블릿 가로 모드 (1200 x 800)",
        "preset_fullscreen": "전체화면 모드",
        "preset_custom": "사용자 지정 해상도",
        "width_label": "너비 (가로 px):",
        "height_label": "높이 (세로 px):",
        "dpi_label": "DPI 배율:",
        "gboard_section": "Gboard (구글 키보드) 설정:",
        "gboard_desc": "Gboard를 통해 한글/다국어 입력 및 노트북 키보드 한/영 전환을 지원합니다.",
        "btn_enable_gboard": "Gboard를 기본 키보드로 활성화",
        "btn_open_ime_settings": "안드로이드 언어/키보드 설정 열기",
        "shortcut_tip": "단축키 안내: 노트북 물리 키보드로 입력 시 [Shift + Space] 또는 [한/영] 키로 전환됩니다.",
        "storage_section": "호스트-안드로이드 폴더 공유:",
        "storage_desc": "리눅스 PC의 폴더를 안드로이드의 Download 폴더(/sdcard/Download)와 공유합니다.",
        "share_downloads_label": "호스트-안드로이드 폴더 공유 활성화",
        "shared_folder_label": "공유할 호스트 폴더 경로:",
        "btn_browse": "폴더 찾기...",
        "btn_open_downloads": "선택된 폴더 열기",
        "network_section": "네트워크 및 유지관리:",
        "btn_fix_network": "방화벽(UFW) 및 인터넷 차단 해결",
        "btn_install_apk": "APK 파일 직접 설치...",
        "btn_stop_session": "Waydroid 종료",
        "btn_launch": "Waydroid 실행하기",
        "status_running": "상태: 실행 중",
        "status_stopped": "상태: 꺼짐",
        "msg_saved": "설정이 저장되었습니다.",
        "msg_apk_success": "APK가 성공적으로 설치되었습니다!",
        "msg_apk_fail": "APK 설치에 실패했습니다.",
        "msg_gboard_done": "Gboard가 기본 키보드로 설정되었습니다.",
        "msg_net_fixed": "네트워크 복구 스크립트를 실행했습니다.",
    },
    Language.JA.value: {
        "title": "Waydroid 設定マネージャー",
        "lang_label": "言語設定:",
        "btn_update": "アップデート",
        "tab_display": "ディスプレイとウィンドウ",
        "tab_input": "キーボードと入力",
        "tab_storage": "ストレージと共有",
        "tab_network": "ネットワークとツール",
        "window_presets": "ウィンドウサイズ プリセット:",
        "preset_phone": "スマホモード (600 x 1024)",
        "preset_tablet_p": "タブレット縦モード (800 x 1200)",
        "preset_tablet_l": "タブレット横モード (1200 x 800)",
        "preset_fullscreen": "全画面表示モード",
        "preset_custom": "カスタム解像度",
        "width_label": "幅 (px):",
        "height_label": "高さ (px):",
        "dpi_label": "DPI 密度:",
        "gboard_section": "Gboard (Google キーボード) 設定:",
        "gboard_desc": "Gboardで日本語入力と物理キーボード切り替えをサポートします。",
        "btn_enable_gboard": "Gboardをデフォルトに設定",
        "btn_open_ime_settings": "Androidキーボード設定を開く",
        "shortcut_tip": "ヒント: 物理キーボードで [Shift + Space] を押して言語を切り替えます。",
        "storage_section": "フォルダ共有オプション:",
        "storage_desc": "ホストPCのフォルダをAndroid (/sdcard/Download) と共有します。",
        "share_downloads_label": "ホスト ↔ Android フォルダ共有を有効化",
        "shared_folder_label": "共有するホストフォルダ:",
        "btn_browse": "参照...",
        "btn_open_downloads": "選択したフォルダを開く",
        "network_section": "ネットワークとメンテナンス:",
        "btn_fix_network": "UFWファイアウォール & ネット修復",
        "btn_install_apk": "APKファイルをインストール...",
        "btn_stop_session": "Waydroid 停止",
        "btn_launch": "Waydroid 起動",
        "status_running": "ステータス: 実行中",
        "status_stopped": "ステータス: 停止中",
        "msg_saved": "設定が保存されました。",
        "msg_apk_success": "APKが正常にインストールされました！",
        "msg_apk_fail": "APKのインストールに失敗しました。",
        "msg_gboard_done": "Gboardがデフォルトキーボードに設定されました。",
        "msg_net_fixed": "ネットワーク設定スクリプトを実行しました。",
    },
    Language.ZH.value: {
        "title": "Waydroid 设置管理器",
        "lang_label": "语言设置:",
        "btn_update": "更新",
        "tab_display": "显示与窗口",
        "tab_input": "键盘与输入",
        "tab_storage": "存储与共享",
        "tab_network": "网络与工具",
        "window_presets": "窗口尺寸预设:",
        "preset_phone": "手机模式 (600 x 1024)",
        "preset_tablet_p": "平板竖屏 (800 x 1200)",
        "preset_tablet_l": "平板横屏 (1200 x 800)",
        "preset_fullscreen": "全屏模式",
        "preset_custom": "自定义分辨率",
        "width_label": "宽度 (px):",
        "height_label": "高度 (px):",
        "dpi_label": "DPI 密度:",
        "gboard_section": "Gboard (谷歌输入法) 设置:",
        "gboard_desc": "Gboard支持多语言输入和实体键盘切换。",
        "btn_enable_gboard": "将Gboard设为默认输入法",
        "btn_open_ime_settings": "打开Android输入法设置",
        "shortcut_tip": "提示: 在实体键盘上按 [Shift + Space] 切换输入语言。",
        "storage_section": "文件夹共享设置:",
        "storage_desc": "将主机电脑文件夹与 Android (/sdcard/Download) 共享。",
        "share_downloads_label": "启用主机与Android文件夹共享",
        "shared_folder_label": "共享的主机文件夹路径:",
        "btn_browse": "浏览...",
        "btn_open_downloads": "打开所选文件夹",
        "network_section": "网络与维护:",
        "btn_fix_network": "修复UFW防火墙与网络",
        "btn_install_apk": "安装APK文件...",
        "btn_stop_session": "停止 Waydroid",
        "btn_launch": "启动 Waydroid",
        "status_running": "状态: 运行中",
        "status_stopped": "状态: 已停止",
        "msg_saved": "设置已成功保存。",
        "msg_apk_success": "APK 安装成功！",
        "msg_apk_fail": "APK 安装失败。",
        "msg_gboard_done": "已将 Gboard 设置为默认输入法。",
        "msg_net_fixed": "网络修复脚本已执行。",
    },
    Language.ES.value: {
        "title": "Administrador de Waydroid",
        "lang_label": "Idioma:",
        "btn_update": "Actualizar",
        "tab_display": "Pantalla y Ventana",
        "tab_input": "Teclado y Entrada",
        "tab_storage": "Almacenamiento",
        "tab_network": "Red y Herramientas",
        "window_presets": "Tamaño de Ventana:",
        "preset_phone": "Modo Movil (600 x 1024)",
        "preset_tablet_p": "Modo Tableta Vertical (800 x 1200)",
        "preset_tablet_l": "Modo Tableta Horizontal (1200 x 800)",
        "preset_fullscreen": "Pantalla Completa",
        "preset_custom": "Resolucion Personalizada",
        "width_label": "Ancho (px):",
        "height_label": "Alto (px):",
        "dpi_label": "Densidad DPI:",
        "gboard_section": "Configuracion de Gboard:",
        "gboard_desc": "Gboard admite escritura multilingue y cambio de idioma en teclado fisico.",
        "btn_enable_gboard": "Establecer Gboard por Defecto",
        "btn_open_ime_settings": "Abrir Ajustes de Teclado Android",
        "shortcut_tip": "Consejo: Usa [Shift + Space] para cambiar de idioma en teclado fisico.",
        "storage_section": "Opciones de Compartir:",
        "storage_desc": "Comparte una carpeta del host con Android (/sdcard/Download).",
        "share_downloads_label": "Habilitar carpeta compartida Host-Android",
        "shared_folder_label": "Carpeta del host a compartir:",
        "btn_browse": "Examinar...",
        "btn_open_downloads": "Abrir Carpeta Seleccionada",
        "network_section": "Red y Mantenimiento:",
        "btn_fix_network": "Reparar Cortafuegos UFW",
        "btn_install_apk": "Instalar archivo APK...",
        "btn_stop_session": "Detener Waydroid",
        "btn_launch": "Iniciar Waydroid",
        "status_running": "Estado: En ejecucion",
        "status_stopped": "Estado: Detenido",
        "msg_saved": "Ajustes guardados correctamente.",
        "msg_apk_success": "APK instalado con exito!",
        "msg_apk_fail": "Error al instalar APK.",
        "msg_gboard_done": "Gboard configurado como teclado predeterminado.",
        "msg_net_fixed": "Script de red ejecutado.",
    },
    Language.DE.value: {
        "title": "Waydroid Einstellungen",
        "lang_label": "Sprache:",
        "btn_update": "Aktualisieren",
        "tab_display": "Anzeige & Fenster",
        "tab_input": "Tastatur & Eingabe",
        "tab_storage": "Speicher & Freigabe",
        "tab_network": "Netzwerk & Tools",
        "window_presets": "Fenstergroessen-Voreinstellungen:",
        "preset_phone": "Smartphone-Modus (600 x 1024)",
        "preset_tablet_p": "Tablet Hochformat (800 x 1200)",
        "preset_tablet_l": "Tablet Querformat (1200 x 800)",
        "preset_fullscreen": "Vollbildmodus",
        "preset_custom": "Benutzerdefinierte Aufloesung",
        "width_label": "Breite (px):",
        "height_label": "Hoehe (px):",
        "dpi_label": "DPI-Dichte:",
        "gboard_section": "Gboard (Google-Tastatur) Einstellungen:",
        "gboard_desc": "Gboard unterstuetzt mehrsprachige Eingabe und Tastaturwechsel.",
        "btn_enable_gboard": "Gboard als Standard festlegen",
        "btn_open_ime_settings": "Android-Tastatureinstellungen oeffnen",
        "shortcut_tip": "Tipp: Mit [Umschalt + Leertaste] zwischen Sprachen wechseln.",
        "storage_section": "Ordnerfreigabe-Optionen:",
        "storage_desc": "Host-Ordner fuer Android (/sdcard/Download) freigeben.",
        "share_downloads_label": "Host-Android Ordnerfreigabe aktivieren",
        "shared_folder_label": "Freizugebender Host-Ordner:",
        "btn_browse": "Durchsuchen...",
        "btn_open_downloads": "Ausgewaehlten Ordner oeffnen",
        "network_section": "Netzwerk & Wartung:",
        "btn_fix_network": "UFW-Firewall & Netzwerk reparieren",
        "btn_install_apk": "APK-Datei installieren...",
        "btn_stop_session": "Waydroid stoppen",
        "btn_launch": "Waydroid starten",
        "status_running": "Status: Laeuft",
        "status_stopped": "Status: Gestoppt",
        "msg_saved": "Einstellungen erfolgreich gespeichert.",
        "msg_apk_success": "APK erfolgreich installiert!",
        "msg_apk_fail": "Installation der APK fehlgeschlagen.",
        "msg_gboard_done": "Gboard als Standardtastatur aktiviert.",
        "msg_net_fixed": "Netzwerk-Skript ausgefuehrt.",
    },
    Language.FR.value: {
        "title": "Gestionnaire Waydroid",
        "lang_label": "Langue :",
        "btn_update": "Mettre à jour",
        "tab_display": "Affichage & Fenetre",
        "tab_input": "Clavier & Saisie",
        "tab_storage": "Stockage & Partage",
        "tab_network": "Reseau & Outils",
        "window_presets": "Prereglages de Taille :",
        "preset_phone": "Mode Telephone (600 x 1024)",
        "preset_tablet_p": "Mode Tablette Portrait (800 x 1200)",
        "preset_tablet_l": "Mode Tablette Paysage (1200 x 800)",
        "preset_fullscreen": "Mode Plein ecran",
        "preset_custom": "Resolution Personnalisee",
        "width_label": "Largeur (px) :",
        "height_label": "Hauteur (px) :",
        "dpi_label": "Densite DPI :",
        "gboard_section": "Parametres Gboard :",
        "gboard_desc": "Gboard prend en charge la saisie multilingue et le clavier physique.",
        "btn_enable_gboard": "Definir Gboard par defaut",
        "btn_open_ime_settings": "Ouvrir parametres clavier Android",
        "shortcut_tip": "Astuce : Utilisez [Shift + Espace] pour changer de langue.",
        "storage_section": "Options de Partage de Dossier :",
        "storage_desc": "Partager un dossier hote avec Android (/sdcard/Download).",
        "share_downloads_label": "Activer le partage de dossier Hote-Android",
        "shared_folder_label": "Dossier hote a partager :",
        "btn_browse": "Parcourir...",
        "btn_open_downloads": "Ouvrir le dossier selectionne",
        "network_section": "Reseau & Maintenance :",
        "btn_fix_network": "Reparer pare-feu UFW",
        "btn_install_apk": "Installer un fichier APK...",
        "btn_stop_session": "Arreter Waydroid",
        "btn_launch": "Lancer Waydroid",
        "status_running": "Statut : En cours",
        "status_stopped": "Statut : Arrete",
        "msg_saved": "Parametres enregistres avec succes.",
        "msg_apk_success": "APK installee avec succes !",
        "msg_apk_fail": "Echec de l'installation de l'APK.",
        "msg_gboard_done": "Gboard configure comme clavier par defaut.",
        "msg_net_fixed": "Script reseau execute.",
    },
    Language.IT.value: {
        "title": "Gestore Impostazioni Waydroid",
        "lang_label": "Lingua:",
        "btn_update": "Aggiorna",
        "tab_display": "Schermo e Finestra",
        "tab_input": "Tastiera e Input",
        "tab_storage": "Archiviazione",
        "tab_network": "Rete e Strumenti",
        "window_presets": "Dimensioni Finestra:",
        "preset_phone": "Modo Telefono (600 x 1024)",
        "preset_tablet_p": "Modo Tablet Verticale (800 x 1200)",
        "preset_tablet_l": "Modo Tablet Orizzontale (1200 x 800)",
        "preset_fullscreen": "Schermo Intero",
        "preset_custom": "Risoluzione Personalizzata",
        "width_label": "Larghezza (px):",
        "height_label": "Altezza (px):",
        "dpi_label": "Densita DPI:",
        "gboard_section": "Impostazioni Gboard:",
        "gboard_desc": "Gboard supporta la digitazione multilingue e la tastiera fisica.",
        "btn_enable_gboard": "Imposta Gboard come Predefinito",
        "btn_open_ime_settings": "Apri Impostazioni Tastiera Android",
        "shortcut_tip": "Suggerimento: Usa [Shift + Spazio] per cambiare lingua sulla tastiera fisica.",
        "storage_section": "Opzioni di Condivisione Cartelle:",
        "storage_desc": "Condividi una cartella host con Android (/sdcard/Download).",
        "share_downloads_label": "Abilita condivisione cartella Host-Android",
        "shared_folder_label": "Cartella host da condividere:",
        "btn_browse": "Sfoglia...",
        "btn_open_downloads": "Apri Cartella Selezionata",
        "network_section": "Rete e Manutenzione:",
        "btn_fix_network": "Ripara Firewall UFW & Rete",
        "btn_install_apk": "Installa file APK...",
        "btn_stop_session": "Ferma Waydroid",
        "btn_launch": "Avvia Waydroid",
        "status_running": "Stato: In esecuzione",
        "status_stopped": "Stato: Arrestato",
        "msg_saved": "Impostazioni salvate con successo.",
        "msg_apk_success": "APK installato con successo!",
        "msg_apk_fail": "Impossibile installare APK.",
        "msg_gboard_done": "Gboard impostata come tastiera predefinita.",
        "msg_net_fixed": "Script di rete eseguito.",
    }
}

LANGUAGE_NAMES: Final[List[Tuple[str, str]]] = [
    (Language.EN.value, "English"),
    (Language.KO.value, "한국어 (Korean)"),
    (Language.JA.value, "日本語 (Japanese)"),
    (Language.ZH.value, "中文 (Chinese)"),
    (Language.ES.value, "Español (Spanish)"),
    (Language.DE.value, "Deutsch (German)"),
    (Language.FR.value, "Français (French)"),
    (Language.IT.value, "Italiano (Italian)"),
]


class WaydroidManagerApp(tk.Tk):
    """Main GUI Application for Managing Waydroid."""

    def __init__(self) -> None:
        super().__init__()
        self.config: AppConfig = AppConfig.load()
        self.current_lang: str = self.config.language
        self.prop_snapshot: Optional[Dict[str, str]] = None
        self.tool_busy = False
        
        self.title("Waydroid Settings Manager")
        self.geometry("640x580")
        self.minsize(580, 520)
        
        self._init_typography()
        self._init_styles()
        self._create_widgets()
        self.update_language(self.current_lang)
        self._run_in_background(waydroid_tools.get_update_url, self._show_update)

    def _init_typography(self) -> None:
        """Configure clean anti-aliased system fonts."""
        available_families = set(tkfont.families())
        candidates = ["Noto Sans CJK KR", "Noto Sans", "Ubuntu", "DejaVu Sans", "Sans"]
        chosen = next((c for c in candidates if c in available_families), "DejaVu Sans")

        self.base_font: Tuple[str, int] = (chosen, 10)
        self.bold_font: Tuple[str, int, str] = (chosen, 10, "bold")
        self.title_font: Tuple[str, int, str] = (chosen, 11, "bold")
        self.italic_font: Tuple[str, int, str] = (chosen, 9, "italic")

        for font_name in ["TkDefaultFont", "TkTextFont", "TkMenuFont"]:
            try:
                tkfont.nametofont(font_name).configure(family=chosen, size=10)
            except tk.TclError:
                pass
        try:
            tkfont.nametofont("TkHeadingFont").configure(family=chosen, size=11, weight="bold")
        except tk.TclError:
            pass

    def _init_styles(self) -> None:
        """Configure ttk widget styles."""
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.style.configure(".", font=self.base_font)
        self.style.configure("TLabel", font=self.base_font)
        self.style.configure("TButton", font=self.base_font, padding=4)
        self.style.configure("TRadiobutton", font=self.base_font)
        self.style.configure("TCheckbutton", font=self.base_font)
        self.style.configure("TNotebook.Tab", font=self.base_font, padding=(10, 4))
        self.style.configure("Accent.TButton", font=self.bold_font, foreground="#ffffff", background="#1a73e8")

    def tr(self, key: str) -> str:
        """Translate a key into the currently active language."""
        lang_dict = TRANSLATIONS.get(self.current_lang, TRANSLATIONS[Language.EN.value])
        return lang_dict.get(key, TRANSLATIONS[Language.EN.value].get(key, key))

    def _create_widgets(self) -> None:
        """Construct the main GUI layout."""
        # Top Language Selector Bar
        top_frame = ttk.Frame(self, padding=(12, 10))
        top_frame.pack(fill="x")
        
        self.lbl_lang = ttk.Label(top_frame, text=self.tr("lang_label"), font=self.bold_font)
        self.lbl_lang.pack(side="left", padx=(0, 8))
        
        self.combo_lang = ttk.Combobox(top_frame, state="readonly", width=22, font=self.base_font)
        self.combo_lang["values"] = [name for _, name in LANGUAGE_NAMES]
        
        lang_codes = [code for code, _ in LANGUAGE_NAMES]
        current_idx = lang_codes.index(self.current_lang) if self.current_lang in lang_codes else 0
        self.combo_lang.current(current_idx)
        self.combo_lang.bind("<<ComboboxSelected>>", self._on_language_change)
        self.combo_lang.pack(side="left")
        
        self.btn_update = ttk.Button(top_frame, text=self.tr("btn_update"))
        self.lbl_status = ttk.Label(top_frame, text="", font=self.italic_font)
        self.lbl_status.pack(side="right", padx=6)
        self._check_status()

        # Tabbed Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        
        self.tab_display = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.tab_display, text=self.tr("tab_display"))
        self._setup_display_tab()
        
        self.tab_input = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.tab_input, text=self.tr("tab_input"))
        self._setup_input_tab()
        
        self.tab_storage = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.tab_storage, text=self.tr("tab_storage"))
        self._setup_storage_tab()
        
        self.tab_network = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.tab_network, text=self.tr("tab_network"))
        self._setup_network_tab()
        self.tab_props = ttk.Frame(self.notebook, padding=16)
        self.notebook.add(self.tab_props, text=self.tr("tab_props"))
        self._setup_props_tab()

        # Bottom Action Bar
        bottom_frame = ttk.Frame(self, padding=(12, 10))
        bottom_frame.pack(fill="x", side="bottom")
        
        self.btn_stop = ttk.Button(bottom_frame, text=self.tr("btn_stop_session"), command=self.stop_waydroid)
        self.btn_stop.pack(side="left", padx=5)
        
        self.btn_launch = ttk.Button(bottom_frame, text=self.tr("btn_launch"), command=self.launch_waydroid)
        self.btn_launch.pack(side="right", padx=5)
        self.lbl_tool_state = ttk.Label(bottom_frame, anchor="center")
        self.lbl_tool_state.pack(side="left", fill="x", expand=True)
        self._update_tool_controls()

    def _setup_display_tab(self) -> None:
        self.lbl_presets = ttk.Label(self.tab_display, text=self.tr("window_presets"), font=self.bold_font)
        self.lbl_presets.pack(anchor="w", pady=(0, 8))
        
        self.mode_var = tk.StringVar(value=self.config.mode)
        
        self.rb_phone = ttk.Radiobutton(
            self.tab_display, text=self.tr("preset_phone"),
            value=WindowMode.PHONE.value, variable=self.mode_var, command=self._on_mode_change
        )
        self.rb_phone.pack(anchor="w", pady=3)
        
        self.rb_tablet_p = ttk.Radiobutton(
            self.tab_display, text=self.tr("preset_tablet_p"),
            value=WindowMode.TABLET_PORTRAIT.value, variable=self.mode_var, command=self._on_mode_change
        )
        self.rb_tablet_p.pack(anchor="w", pady=3)
        
        self.rb_tablet_l = ttk.Radiobutton(
            self.tab_display, text=self.tr("preset_tablet_l"),
            value=WindowMode.TABLET_LANDSCAPE.value, variable=self.mode_var, command=self._on_mode_change
        )
        self.rb_tablet_l.pack(anchor="w", pady=3)
        
        self.rb_full = ttk.Radiobutton(
            self.tab_display, text=self.tr("preset_fullscreen"),
            value=WindowMode.FULLSCREEN.value, variable=self.mode_var, command=self._on_mode_change
        )
        self.rb_full.pack(anchor="w", pady=3)
        
        self.rb_custom = ttk.Radiobutton(
            self.tab_display, text=self.tr("preset_custom"),
            value=WindowMode.CUSTOM.value, variable=self.mode_var, command=self._on_mode_change
        )
        self.rb_custom.pack(anchor="w", pady=3)
        
        # Custom Resolution inputs
        self.custom_frame = ttk.LabelFrame(self.tab_display, text="Custom Size", padding=10)
        self.custom_frame.pack(fill="x", pady=12)
        
        self.lbl_w = ttk.Label(self.custom_frame, text=self.tr("width_label"))
        self.lbl_w.grid(row=0, column=0, padx=5, pady=4, sticky="w")
        self.ent_w = ttk.Entry(self.custom_frame, width=8, font=self.base_font)
        self.ent_w.insert(0, str(self.config.custom_width))
        self.ent_w.grid(row=0, column=1, padx=5, pady=4)
        
        self.lbl_h = ttk.Label(self.custom_frame, text=self.tr("height_label"))
        self.lbl_h.grid(row=0, column=2, padx=5, pady=4, sticky="w")
        self.ent_h = ttk.Entry(self.custom_frame, width=8, font=self.base_font)
        self.ent_h.insert(0, str(self.config.custom_height))
        self.ent_h.grid(row=0, column=3, padx=5, pady=4)
        
        self.lbl_dpi = ttk.Label(self.custom_frame, text=self.tr("dpi_label"))
        self.lbl_dpi.grid(row=0, column=4, padx=5, pady=4, sticky="w")
        self.ent_dpi = ttk.Entry(self.custom_frame, width=6, font=self.base_font)
        self.ent_dpi.insert(0, str(self.config.dpi))
        self.ent_dpi.grid(row=0, column=5, padx=5, pady=4)

    def _setup_input_tab(self) -> None:
        self.lbl_gboard_sec = ttk.Label(self.tab_input, text=self.tr("gboard_section"), font=self.bold_font)
        self.lbl_gboard_sec.pack(anchor="w", pady=(0, 6))
        
        self.lbl_gboard_desc = ttk.Label(self.tab_input, text=self.tr("gboard_desc"), wraplength=560)
        self.lbl_gboard_desc.pack(anchor="w", pady=(0, 12))
        
        self.btn_gboard = ttk.Button(self.tab_input, text=self.tr("btn_enable_gboard"), command=self.enable_gboard)
        self.btn_gboard.pack(anchor="w", pady=4)
        
        self.btn_ime_settings = ttk.Button(self.tab_input, text=self.tr("btn_open_ime_settings"), command=self.open_ime_settings)
        self.btn_ime_settings.pack(anchor="w", pady=4)
        
        self.lbl_tip = ttk.Label(self.tab_input, text=self.tr("shortcut_tip"), foreground="#1a73e8", wraplength=560, font=self.italic_font)
        self.lbl_tip.pack(anchor="w", pady=(16, 0))

    def _setup_storage_tab(self) -> None:
        self.lbl_storage_sec = ttk.Label(self.tab_storage, text=self.tr("storage_section"), font=self.bold_font)
        self.lbl_storage_sec.pack(anchor="w", pady=(0, 4))
        
        self.lbl_storage_desc = ttk.Label(self.tab_storage, text=self.tr("storage_desc"), wraplength=560)
        self.lbl_storage_desc.pack(anchor="w", pady=(0, 10))
        
        self.share_var = tk.BooleanVar(value=self.config.share_downloads)
        self.cb_share = ttk.Checkbutton(
            self.tab_storage,
            text=self.tr("share_downloads_label"),
            variable=self.share_var,
            command=self._on_share_toggle
        )
        self.cb_share.pack(anchor="w", pady=6)
        
        self.folder_frame = ttk.LabelFrame(self.tab_storage, text="Shared Folder Location", padding=10)
        self.folder_frame.pack(fill="x", pady=8)
        
        self.lbl_folder_path = ttk.Label(self.folder_frame, text=self.tr("shared_folder_label"))
        self.lbl_folder_path.pack(anchor="w", pady=(0, 4))
        
        path_row = ttk.Frame(self.folder_frame)
        path_row.pack(fill="x", pady=2)
        
        self.ent_folder = ttk.Entry(path_row, font=self.base_font)
        self.ent_folder.insert(0, self.config.shared_folder_path)
        self.ent_folder.pack(side="left", fill="x", expand=True, padx=(0, 6))
        
        self.btn_browse = ttk.Button(path_row, text=self.tr("btn_browse"), command=self.browse_folder)
        self.btn_browse.pack(side="right")
        
        self.btn_open_dl = ttk.Button(self.tab_storage, text=self.tr("btn_open_downloads"), command=self.open_downloads)
        self.btn_open_dl.pack(anchor="w", pady=10)

    def _setup_network_tab(self) -> None:
        self.lbl_net_sec = ttk.Label(self.tab_network, text=self.tr("network_section"), font=self.bold_font)
        self.lbl_net_sec.pack(anchor="w", pady=(0, 8))
        
        self.btn_fix_net = ttk.Button(self.tab_network, text=self.tr("btn_fix_network"), command=self.fix_network)
        self.btn_fix_net.pack(anchor="w", pady=4)
        
        self.btn_apk = ttk.Button(self.tab_network, text=self.tr("btn_install_apk"), command=self.install_apk)
        self.btn_apk.pack(anchor="w", pady=4)

        ttk.Separator(self.tab_network).pack(fill="x", pady=12)
        self.btn_device_id = ttk.Button(self.tab_network, command=self.extract_device_id)
        self.btn_device_id.pack(anchor="w", pady=4)
        self.btn_report = ttk.Button(self.tab_network, command=self.generate_report)
        self.btn_report.pack(anchor="w", pady=4)
        self.include_logs = tk.BooleanVar(value=False)
        self.cb_include_logs = ttk.Checkbutton(self.tab_network, variable=self.include_logs)
        self.cb_include_logs.pack(anchor="w", pady=4)

    def _setup_props_tab(self) -> None:
        self.lbl_props_help = ttk.Label(self.tab_props, wraplength=500)
        self.lbl_props_help.pack(anchor="w", pady=(0, 8))
        fields = ttk.Frame(self.tab_props)
        fields.pack(fill="x")
        fields.columnconfigure(1, weight=1)
        self.prop_labels: Dict[str, ttk.Label] = {}
        self.prop_combos: Dict[str, ttk.Combobox] = {}
        self.prop_entries: Dict[str, ttk.Entry] = {}
        for row, name in enumerate(waydroid_tools.PROP_NAMES):
            label = ttk.Label(fields)
            label.grid(row=row, column=0, sticky="w", padx=(0, 12), pady=3)
            self.prop_labels[name] = label
            if name in waydroid_tools.BOOL_PROPS:
                combo = ttk.Combobox(fields, state="readonly", width=22)
                combo.grid(row=row, column=1, sticky="w", pady=3)
                self.prop_combos[name] = combo
            else:
                entry = ttk.Entry(fields)
                entry.grid(row=row, column=1, sticky="ew", pady=3)
                self.prop_entries[name] = entry
        self.lbl_package_help = ttk.Label(self.tab_props, wraplength=500)
        self.lbl_package_help.pack(anchor="w", pady=(8, 10))
        actions = ttk.Frame(self.tab_props)
        actions.pack(fill="x")
        self.btn_read_props = ttk.Button(actions, command=self.load_props)
        self.btn_read_props.pack(side="left", padx=(0, 6))
        self.btn_apply_props = ttk.Button(actions, command=self.save_props)
        self.btn_apply_props.pack(side="left")

    def _on_language_change(self, _event: Optional[tk.Event] = None) -> None:
        selected_idx = self.combo_lang.current()
        if 0 <= selected_idx < len(LANGUAGE_NAMES):
            self.current_lang = LANGUAGE_NAMES[selected_idx][0]
            self.config.language = self.current_lang
            self.config.save()
            self.update_language(self.current_lang)

    def update_language(self, lang_code: str) -> None:
        """Update all UI text labels dynamically."""
        self.current_lang = lang_code
        self.title(self.tr("title"))
        self.lbl_lang.config(text=self.tr("lang_label"))
        self.btn_update.config(text=self.tr("btn_update"))
        
        # Tabs
        self.notebook.tab(0, text=self.tr("tab_display"))
        self.notebook.tab(1, text=self.tr("tab_input"))
        self.notebook.tab(2, text=self.tr("tab_storage"))
        self.notebook.tab(3, text=self.tr("tab_network"))
        self.notebook.tab(self.tab_props, text=self.tr("tab_props"))
        
        # Display tab
        self.lbl_presets.config(text=self.tr("window_presets"))
        self.rb_phone.config(text=self.tr("preset_phone"))
        self.rb_tablet_p.config(text=self.tr("preset_tablet_p"))
        self.rb_tablet_l.config(text=self.tr("preset_tablet_l"))
        self.rb_full.config(text=self.tr("preset_fullscreen"))
        self.rb_custom.config(text=self.tr("preset_custom"))
        self.lbl_w.config(text=self.tr("width_label"))
        self.lbl_h.config(text=self.tr("height_label"))
        self.lbl_dpi.config(text=self.tr("dpi_label"))
        
        # Input tab
        self.lbl_gboard_sec.config(text=self.tr("gboard_section"))
        self.lbl_gboard_desc.config(text=self.tr("gboard_desc"))
        self.btn_gboard.config(text=self.tr("btn_enable_gboard"))
        self.btn_ime_settings.config(text=self.tr("btn_open_ime_settings"))
        self.lbl_tip.config(text=self.tr("shortcut_tip"))
        
        # Storage tab
        self.lbl_storage_sec.config(text=self.tr("storage_section"))
        self.lbl_storage_desc.config(text=self.tr("storage_desc"))
        self.cb_share.config(text=self.tr("share_downloads_label"))
        self.lbl_folder_path.config(text=self.tr("shared_folder_label"))
        self.btn_browse.config(text=self.tr("btn_browse"))
        self.btn_open_dl.config(text=self.tr("btn_open_downloads"))
        
        # Network tab
        self.lbl_net_sec.config(text=self.tr("network_section"))
        self.btn_fix_net.config(text=self.tr("btn_fix_network"))
        self.btn_apk.config(text=self.tr("btn_install_apk"))
        self.btn_device_id.config(text=self.tr("device_id"))
        self.btn_report.config(text=self.tr("generate_report"))
        self.cb_include_logs.config(text=self.tr("include_logs"))

        self.lbl_props_help.config(text=self.tr("props_help"))
        self.lbl_package_help.config(text=self.tr("package_help"))
        self.btn_read_props.config(text=self.tr("read_props"))
        self.btn_apply_props.config(text=self.tr("apply_props"))
        for name, label in self.prop_labels.items():
            label.config(text=self.tr(f"prop_{name}"))
        for name, combo in self.prop_combos.items():
            self._set_prop_choice(name, max(0, combo.current()))
        
        # Bottom
        self.btn_stop.config(text=self.tr("btn_stop_session"))
        self.btn_launch.config(text=self.tr("btn_launch"))
        self._update_tool_controls()
        self.update_idletasks()
        self.minsize(max(580, self.notebook.winfo_reqwidth() + 24), 520)
        self._check_status()

    def _prop_choices(self, name: str) -> Tuple[str, ...]:
        current = (self.prop_snapshot or {}).get(name, "")
        if current not in PROP_BOOL_VALUES:
            return (*PROP_BOOL_VALUES, current)
        return PROP_BOOL_VALUES

    def _set_prop_choice(self, name: str, index: int) -> None:
        combo = self.prop_combos[name]
        labels = [self.tr(f"prop_{key}") for key in ("default", "on", "off")]
        labels.extend(self._prop_choices(name)[len(PROP_BOOL_VALUES):])
        combo.configure(values=labels)
        combo.current(index)

    def _update_tool_controls(self) -> None:
        busy_state = ["disabled" if self.tool_busy else "!disabled"]
        for widget in (self.btn_device_id, self.btn_report, self.cb_include_logs, self.btn_read_props):
            widget.state(busy_state)
        can_edit = not self.tool_busy and self.prop_snapshot is not None
        edit_state = ["!disabled" if can_edit else "disabled"]
        for widget in (self.btn_apply_props, *self.prop_combos.values(), *self.prop_entries.values()):
            widget.state(edit_state)
        self.lbl_tool_state.config(text=self.tr("tool_busy") if self.tool_busy else "")

    def _run_in_background(
        self, task: Callable[[], ToolResult], done: Callable[[Future[ToolResult]], None]
    ) -> None:
        future: Future[ToolResult] = Future()

        def run() -> None:
            try:
                future.set_result(task())
            except Exception as exc:
                future.set_exception(exc)

        def finish() -> None:
            if future.done():
                done(future)
            else:
                self.after(75, finish)

        Thread(target=run, daemon=True).start()
        self.after(75, finish)

    def _run_tool(self, task: Callable[[], ToolResult], done: Callable[[ToolResult], None]) -> None:
        if self.tool_busy:
            return
        self.tool_busy = True
        self._update_tool_controls()

        def finish(future: Future[ToolResult]) -> None:
            self.tool_busy = False
            self._update_tool_controls()
            try:
                done(future.result())
            except waydroid_tools.ToolError as exc:
                message = self.tr(exc.translation_key) if exc.translation_key else str(exc)
                messagebox.showerror("Waydroid", message, parent=self)
            except OSError as exc:
                messagebox.showerror("Waydroid", str(exc), parent=self)

        self._run_in_background(task, finish)

    def _show_update(self, checked: Future[Optional[str]]) -> None:
        release_url = checked.result()
        if release_url:
            self.btn_update.config(command=lambda: webbrowser.open(release_url))
            self.btn_update.pack(side="right", padx=(6, 0), before=self.lbl_status)

    def load_props(self) -> None:
        def show_values(values: Dict[str, str]) -> None:
            self.prop_snapshot = values
            self._update_tool_controls()
            for name in self.prop_combos:
                self._set_prop_choice(name, self._prop_choices(name).index(values[name]))
            for name, entry in self.prop_entries.items():
                entry.delete(0, tk.END)
                entry.insert(0, values[name])

        self._run_tool(waydroid_tools.read_props, show_values)

    def save_props(self) -> None:
        if self.prop_snapshot is None:
            return
        values = {name: self._prop_choices(name)[combo.current()] for name, combo in self.prop_combos.items()}
        values.update({name: entry.get().strip() for name, entry in self.prop_entries.items()})
        changes = {name: value for name, value in values.items() if self.prop_snapshot[name] != value}
        if not changes:
            messagebox.showinfo("Waydroid", self.tr("props_no_changes"), parent=self)
            return

        def saved(_result: None) -> None:
            self.prop_snapshot = values
            for name in self.prop_combos:
                self._set_prop_choice(name, self._prop_choices(name).index(values[name]))
            messagebox.showinfo("Waydroid", self.tr("props_applied"), parent=self)

        self._run_tool(lambda: waydroid_tools.apply_props(changes), saved)

    def extract_device_id(self) -> None:
        self._run_tool(lambda: waydroid_tools.get_device_id(graphical=True), self._show_device_id)

    def _show_device_id(self, device_id: str) -> None:
        dialog = tk.Toplevel(self)
        dialog.title(self.tr("device_id"))
        dialog.transient(self)
        body = ttk.Frame(dialog, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self.tr("gsf_register_help"), wraplength=350).pack(anchor="w", pady=(0, 8))
        entry = ttk.Entry(body, width=30)
        entry.insert(0, device_id)
        entry.state(["readonly"])
        entry.pack(fill="x", pady=(0, 12))
        actions = ttk.Frame(body)
        actions.pack(fill="x")

        def copy_id() -> None:
            self.clipboard_clear()
            self.clipboard_append(device_id)
            btn_copy.config(text=self.tr("copied_id"))

        btn_copy = ttk.Button(actions, text=self.tr("copy_id"), command=copy_id)
        btn_copy.pack(side="left", padx=(0, 6))
        ttk.Button(
            actions, text=self.tr("open_registration"),
            command=lambda: webbrowser.open(waydroid_tools.GOOGLE_REGISTRATION_URL),
        ).pack(side="left")
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        entry.focus_set()

    def generate_report(self) -> None:
        filename = filedialog.asksaveasfilename(
            parent=self, title=self.tr("generate_report"), initialfile="waydroid-report.txt",
            defaultextension=".txt", filetypes=[("Text", "*.txt")],
        )
        if not filename:
            return
        path = Path(filename)
        include_logs = self.include_logs.get()

        def save_report() -> None:
            report = waydroid_tools.build_report(include_logs=include_logs)
            temp_path = None
            try:
                with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:
                    temp_path = Path(output.name)
                    output.write(report)
                temp_path.replace(path)
            finally:
                if temp_path is not None:
                    temp_path.unlink(missing_ok=True)

        def saved(_result: None) -> None:
            messagebox.showinfo("Waydroid", f"{self.tr('report_saved')}\n{path}", parent=self)

        self._run_tool(save_report, saved)

    def _on_mode_change(self) -> None:
        mode = self.mode_var.get()
        self.config.mode = mode
        if mode == WindowMode.PHONE.value:
            self.config.width, self.config.height = 600, 1024
        elif mode == WindowMode.TABLET_PORTRAIT.value:
            self.config.width, self.config.height = 800, 1200
        elif mode == WindowMode.TABLET_LANDSCAPE.value:
            self.config.width, self.config.height = 1200, 800
        elif mode == WindowMode.FULLSCREEN.value:
            self.config.width, self.config.height = 0, 0
        elif mode == WindowMode.CUSTOM.value:
            try:
                self.config.width = int(self.ent_w.get())
                self.config.height = int(self.ent_h.get())
                self.config.dpi = int(self.ent_dpi.get())
                self.config.custom_width = self.config.width
                self.config.custom_height = self.config.height
            except ValueError:
                pass
        self.config.save()

    def _on_share_toggle(self) -> None:
        self.config.share_downloads = self.share_var.get()
        self.config.shared_folder_path = self.ent_folder.get().strip()
        self.config.save()

    def browse_folder(self) -> None:
        """Open directory chooser dialog."""
        folder = filedialog.askdirectory(title="Select Folder to Share with Android")
        if folder:
            self.ent_folder.delete(0, tk.END)
            self.ent_folder.insert(0, folder)
            self.config.shared_folder_path = folder
            self.config.save()

    def _check_status(self) -> None:
        """Query Waydroid daemon status and update UI badge."""
        try:
            proc = subprocess.run(
                ["waydroid", "status"],
                capture_output=True, text=True, check=False, timeout=2,
            )
            if "Session:\tRUNNING" in proc.stdout or "Session: RUNNING" in proc.stdout:
                self.lbl_status.config(text=self.tr("status_running"), foreground="#2e7d32")
            else:
                self.lbl_status.config(text=self.tr("status_stopped"), foreground="#757575")
        except (OSError, subprocess.TimeoutExpired):
            self.lbl_status.config(text=self.tr("status_stopped"), foreground="#757575")

    def enable_gboard(self) -> None:
        """Enable Gboard as default IME via waydroid shell."""
        try:
            ime_id = "com.google.android.inputmethod.latin/com.android.inputmethod.latin.LatinIME"
            subprocess.run(["waydroid", "shell", "ime", "enable", ime_id], check=False)
            subprocess.run(["waydroid", "shell", "ime", "set", ime_id], check=False)
            messagebox.showinfo("Waydroid", self.tr("msg_gboard_done"))
        except OSError as err:
            messagebox.showerror("Error", str(err))

    def open_ime_settings(self) -> None:
        """Open Android Language & Input settings."""
        try:
            subprocess.Popen(["waydroid", "shell", "am", "start", "-a", "android.settings.INPUT_METHOD_SETTINGS"])
        except OSError as err:
            messagebox.showerror("Error", str(err))

    def open_downloads(self) -> None:
        """Open shared folder in native file manager."""
        target_path = Path(self.ent_folder.get().strip() or DEFAULT_SHARED_DIR)
        if target_path.exists():
            subprocess.Popen(["xdg-open", str(target_path)])

    def fix_network(self) -> None:
        """Run network diagnostics and firewall repair script."""
        script = SCRIPT_DIR / "diagnose_and_fix_network.sh"
        if script.is_file():
            subprocess.Popen(["x-terminal-emulator", "-e", f"bash {script}"])
            messagebox.showinfo("Waydroid", self.tr("msg_net_fixed"))

    def install_apk(self) -> None:
        """Open file dialog to install an APK."""
        file_path = filedialog.askopenfilename(
            title="Select APK File",
            filetypes=[("Android Package", "*.apk"), ("All Files", "*.*")]
        )
        if file_path:
            installer = SCRIPT_DIR / "install_apk.sh"
            try:
                res = subprocess.run([str(installer), file_path], capture_output=True, text=True, check=False)
                if res.returncode == 0:
                    messagebox.showinfo("Waydroid", self.tr("msg_apk_success"))
                else:
                    messagebox.showerror("Waydroid", f"{self.tr('msg_apk_fail')}\n{res.stderr or res.stdout}")
            except OSError as err:
                messagebox.showerror("Error", str(err))

    def stop_waydroid(self) -> None:
        """Stop Waydroid session."""
        subprocess.run(["waydroid", "session", "stop"], check=False)
        self._check_status()

    def launch_waydroid(self) -> None:
        """Apply current configuration and start Waydroid."""
        self._on_mode_change()
        self._on_share_toggle()
        runner = SCRIPT_DIR / "run_waydroid.sh"
        subprocess.Popen([str(runner)])
        self.after(3000, self._check_status)


if __name__ == "__main__":
    app = WaydroidManagerApp()
    app.mainloop()
