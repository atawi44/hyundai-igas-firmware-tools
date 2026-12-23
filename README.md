<div align="center">

**🌐 Language / اللغة:** **English** | **[العربية 🇸🇦](README_AR.md)**

</div>

---

# Hyundai iGAS (Gen5) Firmware & KOR → MES Localization Tools

Tools and verified step-by-step guides for decrypting Hyundai Mobis Standard Gen5 (`iGAS` / `Telechips TCC8931`) firmware, converting Korean (`KOR`) **Hyundai Grandeur IG (2018–2019)** head units to **full Middle East (`MES`) Arabic/English firmware + GCC Radio + Maps** via software (no disassembly), and recovering bricked units.

---

## Choose Your Path

| Your Head Unit Status | Guide to Follow | Hardware Needed |
| :--- | :--- | :--- |
| **Working Korean (`KOR`) Head Unit** *(Normal conversion & Arabic localization)* | **[`docs/KOR_TO_MES_CONVERSION_GUIDE.md`](docs/KOR_TO_MES_CONVERSION_GUIDE.md)** *([العربية](docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md))* | **Software-only!** Laptop + USB cable (or Wi-Fi) + SD card *(No disassembly, no eMMC programmer, zero bootloops)* |
| **Already Bricked / Stuck in 3-Minute Reboot Loop** *(`Preparing Quick Boot Image`)* | **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK.md)** *([العربية](docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md))* | Emergency hardware recovery via **1-Bit eMMC ISP** (`XGecu T48` + `EMMC_ISP` adapter) |

---

## Tools & Documentation Overview

| File | Purpose |
| :--- | :--- |
| [`hyundai_gui.py`](hyundai_gui.py) / [`START_GUI.bat`](START_GUI.bat) | **Easy Beginner GUI Wizard (`AR / EN`):** double-click desktop tool that decrypts, patches `ro.QB.enable=0`, connects ADB (USB or Wi-Fi), forces mandatory backup, and safely flashes `Grandeur IG` & `Santa Fe TM` with zero terminal commands. |
| [`hyundai_crack.py`](hyundai_crack.py) | Automated ZipCrypto known-plaintext key recovery (`bkcrack`), inner `update.zip` / `otacerts.zip` extraction, and double-SHA512 Mobis ZIP password calculator. |
| [`patch_mes_system.py`](patch_mes_system.py) | **No-QuickBoot System Patcher:** patches extracted Middle East `system.ext4` (`ro.QB.enable=1` → `ro.QB.enable=0`) directly on Windows/macOS/Linux so it boots cleanly on Korean hardware with **zero bootloops**. |
| [`docs/KOR_TO_MES_CONVERSION_GUIDE.md`](docs/KOR_TO_MES_CONVERSION_GUIDE.md) | **Complete Software Conversion Guide (`KOR → MES`):** decrypting MES firmware, patching `system.ext4`, entering Engineering Mode, enabling ADB, escalating to root via `/system/bin/amossu`, backing up partitions, flashing via `dd`, and loading Middle East maps on SD. |
| [`FIRMWARE_ANALYSIS.md`](FIRMWARE_ANALYSIS.md) | Deep-dive reverse engineering report on `STDGEN5` update packages, `onebin/` vehicle variants, RSA OTA certificates, and `lk.rom` bootloader internals *([العربية](FIRMWARE_ANALYSIS_AR.md))*. |
| [`igas_emmc_isp_tool.py`](igas_emmc_isp_tool.py) | *(Emergency ISP only)* Parses raw eMMC `MBR + Extended EBR` dumps, inspects `p8 (misc)` BCB flags, extracts `lk.rom` from `BOOT1.BIN`, and builds `64 KB`-aligned chunks for `XGecu Xgpro`. |
| [`docs/BOOTLOOP_EMMC_ISP_UNBRICK.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK.md) | *(Emergency ISP only)* Hardware unbrick runbook & verified PCB solder pinout (`D_AUDIO+ MAIN_DUAL` `M3042001513`) for units already trapped in the QuickBoot loop. |

---

## Quick Start: Safe KOR → MES Conversion (No Disassembly)

If your Korean head unit works normally, **you will never enter a bootloop and do NOT need an eMMC programmer**:

### 1. Decrypt & Patch Middle East Firmware (`2017_19_Azera_ME`)
```cmd
:: 1. Decrypt update_package.zip (using bkcrack + 7-Zip)
python hyundai_crack.py update_package.zip

:: 2. Disable QuickBoot (ro.QB.enable=0) inside extracted system.ext4
python patch_mes_system.py update_extracted\system.ext4 -o 07_system_MES_NO_QB.ext4
```

### 2. Enable ADB & Flash via Built-in Root (`amossu`)
1. On the head unit: **Settings → General → SW Info** → tap **5× left** of `Update`, **2× right** of `Update` → enter PIN **`0567`** (or `2306`).
2. Enable **ADB USB** (under `Module Info → ADB Setting`, or via `Diagnosis → Factory Test` commands `0A 01` → `65 01` → `0A 02`) or **Wi-Fi ADB**.
3. Open `adb shell`, escalate to root with `/system/bin/amossu`, back up your original partitions to SD, and flash **`07_system_MES_NO_QB.ext4` (`p2`) + `boot.img` (`p1`) + `recovery.img` (`p6`)** (leaving factory `mmcblk0boot0` / `lk.rom` untouched) followed by a data wipe and Middle East Map SD card setup.

👉 **Follow every command step-by-step in [`docs/KOR_TO_MES_CONVERSION_GUIDE.md`](docs/KOR_TO_MES_CONVERSION_GUIDE.md) ([النسخة العربية](docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md)).**

---

## Known Firmware Keys & Passwords (`hyundai_crack.py`)

| Firmware | Package Date | ZipCrypto Keys (`bkcrack`) | Archive Password |
| :--- | :--- | :--- | :--- |
| `V119 KOR` | 31 Jul 2020 | `9932e869 a3deb24d c6838559` | — |
| `V142 MES` (`IG.MES.SOP.V142.250616.STD_H`) | 16 Jun 2025 | `7c629412 1b648727 7125c267` | `9659752E23D1D9982B8B9A642CC9` |
| `V141 KOR` (`HYUNDAID.KOR.SOP.V141.260114.STD_H`) | 14 Jan 2026 | `43043bc0 37d3884a ef0cc88c` | `DE4453F2728293C3A5B3026051FB` |
| `V142 MES Santa Fe TM` (`TM.MES.SOP.V142.250616.STD_M`) | 16 Jun 2025 | `bb080e45 9677d5a1 62564090` | `AFB2A4D25F0D6EEA1C366DA78594` |
| `V141 KOR Santa Fe TM` (`HYUNDAIC.KOR.SOP.V141.260114`) | 14 Jan 2026 | `289c1a5b b80dd2aa 46eb1d47` | `0CD4D3FBF9AD40E3FBFD7B1437CB` |

---

## Emergency Bootloop Recovery (Separate Section)

If someone previously flashed an **unpatched** `MES system.ext4` (`ro.QB.enable=1`) and lost ADB access due to the 3-minute QuickBoot reboot cycle:
- See **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK.md)** ([النسخة العربية](docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md)) and **[`igas_emmc_isp_tool.py`](igas_emmc_isp_tool.py)** for the hardware-verified 1-Bit eMMC ISP recovery procedure.

---

## Supported Vehicles
- **Hyundai Grandeur IG (2018–2019) / Hyundai Azera** — Mobis Standard Gen5 (`iGAS` / `IGAH`, `Telechips TCC8931`, Android 4.2.2).
- **Hyundai Santa Fe TM (2018–2020)** — Mobis Standard Gen5 (`DAUDIO+_M`, `HYUNDAIC.KOR` / `TM.MES`, Android 4.2.2). *(Note: Santa Fe `KOR lk.rom` also lacks QuickBoot, so `patch_mes_system.py` / `hyundai_gui.py` is mandatory!)*

## References
- [Hyundai Head Unit ZipCrypto Research — xakcop](https://xakcop.com/post/hyundai-hack/)
- [How I Hacked my Car — Programming With Style](https://programmingwithstyle.com/posts/howihackedmycarpart5/)
- [bkcrack — ZipCrypto known-plaintext attack](https://github.com/kimci86/bkcrack)

## Disclaimer
For educational, research, and personal vehicle use only. Always verify full partition backups before writing to flash storage.
