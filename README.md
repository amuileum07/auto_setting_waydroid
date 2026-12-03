# Waydroid Auto Setup Suite 🚀

**English** | [한국어 (Korean)](README_KR.md)

An all-in-one automated setup and management suite for running **Waydroid** (Android container) seamlessly on **Linux Mint (Cinnamon / X11)** and **Ubuntu / Debian** systems.

Includes a **multi-language Python GUI Settings Manager** (supporting 8 languages), automated **ARM Translation (libndk / libhoudini)**, **UFW firewall/network fixes**, **Aurora Store**, **host-container file sharing**, and **desktop launchers**.

---

## ✨ Key Features

* 🖥️ **GUI Settings Manager (`waydroid_gui.py`)**:
  * **8 Languages supported**: English (Default), 한국어 (Korean), 日本語 (Japanese), 中文 (Chinese), Español (Spanish), Deutsch (German), Français (French), Italiano (Italian).
  * **Window Size & Mode Presets**: Phone (600×1024), Tablet Portrait (800×1200), Tablet Landscape (1200×800), Fullscreen, and Custom Resolutions.
  * **One-Click Gboard & Input Helper**: Quick IME enabling and physical keyboard `Shift + Space` language switching guide.
  * **Host File Sharing**: Shared `~/Downloads` folder with Android (`/sdcard/Download`).
  * **Network Diagnostic & Maintenance**: One-click UFW and DNS resolver.
  * **Props and support tools** let you edit Waydroid properties, copy the Google Play device ID, and save a diagnostic report.
* ⚡ The **automated installer** (`install.sh`) sets up Waydroid, ARM translation, and desktop shortcuts. It supports unattended runs.
* 🧹 The **uninstaller** (`uninstall.sh`) removes Waydroid, its images, Android app data, and shortcuts.

---

## ⚡ Quick Start

Run these commands as your desktop user on Linux.

```bash
git clone https://github.com/amuileum07/auto_setting_waydroid.git
cd auto_setting_waydroid
./install.sh
```

The installer asks for confirmation before installing packages and changing firewall and IP forwarding settings. To accept setup prompts in advance, authorize sudo first.

```bash
sudo -v
./install.sh --yes
```

Fresh installations use the VANILLA image by default. To install Google apps on a fresh setup, run `./install.sh --image GAPPS`. You can combine this option with `-y`.

---

## 📂 Repository Contents

| File | Description |
| :--- | :--- |
| **`install.sh`** | Master one-click installer for Waydroid, ARM translation, network fixes, and GUI shortcuts |
| **`waydroid_gui.py`** | Multi-language graphical settings manager and session controller |
| **`waydroid_tools.py`** | Shared tools and terminal commands for device ID and diagnostics |
| **`run_waydroid.sh`** | Universal launcher supporting both X11 (via Weston) and native Wayland sessions |
| **`create_desktop_shortcut.sh`** | Generates desktop and application menu shortcut icons |
| **`install_apk.sh`** | Helper script to easily sideload APK files into Waydroid |
| **`diagnose_and_fix_network.sh`** | Standalone script to resolve UFW firewall blocking, IP forwarding, and DNS issues |
| **`uninstall.sh`** | Clean uninstaller to purge containers, configurations, and shortcuts |
| **`LICENSE`** | MIT License |

---

## 📖 How to Use

### 1. Launching GUI Settings Manager
* Double-click **`Waydroid Settings Manager`** on your Desktop or launch `python3 waydroid_gui.py`.
* Select your preferred window size (Phone, Tablet, or Fullscreen) and launch Waydroid directly.

### 2. Installing Android Apps (Aurora Store)
1. In the Waydroid window, swipe up from the bottom to open the App Drawer.
2. Launch **Aurora Store**, choose **Anonymous Login**, and search for your desired Android apps.

### 3. Multilingual Typing (Gboard)
1. Install **Gboard** from Aurora Store.
2. Click **"Set Gboard as Default Keyboard"** in the Settings GUI Manager (or navigate to Android **Settings → System → Languages & input**).
3. On physical laptop keyboards, toggle input languages using **`Shift + Space`**.

### 4. Adjusting Waydroid Props

While Waydroid is running, open **Props**, choose **Read Current Values**, then **Apply Changes** after editing. The panel covers multi-window mode, reverse scrolling, idle suspend, red and blue color swapping, fake Wi-Fi, and fake touch. Select **System default** or clear a package list to reset a value. Restart the Waydroid session to apply any properties that require it. [Waydroid Prop Options](https://docs.waydro.id/usage/waydroid-prop-options)

### 5. Registering a GAPPS Device for Google Play

Open the Play Store in Waydroid once, then select **Network & Tools → Google Play Device ID** in the settings manager. Approve the administrator prompt, copy the Google Services Framework ID, and enter it on Google's registration page. [Waydroid certification guide](https://docs.waydro.id/faq/google-play-certification)

You can also retrieve the ID from a terminal.

```bash
python3 waydroid_tools.py device-id
```

### 6. Reporting a Problem

Choose **Network & Tools → Save Diagnostic Report** to collect the Linux and Waydroid versions, container and session state, and basic network checks. You can opt in to a short Waydroid host log excerpt. Review the saved text before attaching it to a [GitHub bug report](https://github.com/amuileum07/auto_setting_waydroid/issues/new?template=bug_report.yml).

```bash
python3 waydroid_tools.py report > waydroid-report.txt
# Add --include-logs to include recent Waydroid host logs.
```

---

## 🗑️ Uninstallation

To remove Waydroid, its images, and Android app data, run the following command and confirm the prompt.

```bash
./uninstall.sh
```

For unattended removal, run `sudo -v` followed by `./uninstall.sh --yes` from the same terminal.

## Development Checks

### ShellCheck

```bash
shellcheck -- *.sh
```

### Ruff

```bash
pipx run --spec ruff==0.17.6 ruff check .
```

### GitHub Actions

The Ubuntu workflow runs both linters, Bash syntax checks, and the regression tests on pull requests and pushes to `main`. To run the tests locally, use `python3 -m unittest discover -s tests -v`.

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).
