# Hyundai iGAS (Gen5) Firmware & eMMC ISP Tools

Tools and hardware-verified documentation for decrypting, analyzing, region-converting (`KOR → MES`), and unbricking Hyundai Mobis Standard Gen5 (`iGAS` / `Telechips TCC8931`) head units.

---

## What's Inside

| File / Guide | Description |
| :--- | :--- |
| [`hyundai_crack.py`](hyundai_crack.py) | Known-plaintext ZipCrypto key recovery (`bkcrack`), inner `update.zip` / `otacerts.zip` extraction, and double-SHA512 Mobis ZIP password calculator. |
| [`igas_emmc_isp_tool.py`](igas_emmc_isp_tool.py) | Raw eMMC dump utility: parses the `MBR + Extended EBR` partition chain, checks `p8 (misc)` for stuck QuickBoot recovery flags, extracts `lk.rom` from `BOOT1.BIN`, and builds `64 KB`-aligned flash chunks for **XGecu T48 (`Xgpro`)**. |
| [`FIRMWARE_ANALYSIS.md`](FIRMWARE_ANALYSIS.md) | Deep-dive analysis of `STDGEN5` update packages, `onebin/` variant properties, OTA RSA certificates, and `lk.rom` bootloader internals. |
| [`docs/EMMC_ISP_UNBRICK_AND_MES_CONVERSION.md`](docs/EMMC_ISP_UNBRICK_AND_MES_CONVERSION.md) | **Complete KOR → MES conversion & 1-Bit eMMC ISP unbrick guide** (verified PCB pinout for `D_AUDIO+ MAIN_DUAL` `M3042001513`, QuickBoot loop root cause, ADB software conversion, and `XGecu T48` flashing workflow). |

---

## 1. Firmware Decryption (`hyundai_crack.py`)

Hyundai iGAS head units use legacy PKWARE ZipCrypto encryption for `update_package.zip`. `hyundai_crack.py` automates the known-plaintext attack against `otacerts.zip`, based on [xakcop.com/post/hyundai-hack/](https://xakcop.com/post/hyundai-hack/).

### Requirements
- Python 3.8+
- [bkcrack](https://github.com/kimci86/bkcrack) — place `bkcrack.exe` next to `hyundai_crack.py`
- [7-Zip](https://www.7-zip.org/) — installed at `C:\Program Files\7-Zip\7z.exe`

### Usage
```cmd
:: Auto-detect internal ZIP date, recover keys, and unpack update.zip + otacerts.zip
python hyundai_crack.py update_package.zip

:: Compute Mobis double-SHA512 ZIP password from build.prop properties
python hyundai_crack.py --password

:: Generate bkcrack .bat script only
python hyundai_crack.py update_package.zip --bat-only
```

### Known Firmware Keys & Passwords

| Firmware | Package Date | ZipCrypto Keys | Archive Password |
| :--- | :--- | :--- | :--- |
| `V119 KOR` | 31 Jul 2020 | `9932e869 a3deb24d c6838559` | — |
| `V142 MES` (`IG.MES.SOP.V142.250616.STD_H`) | 16 Jun 2025 | `7c629412 1b648727 7125c267` | `9659752E23D1D9982B8B9A642CC9` |
| `V141 KOR` (`HYUNDAID.KOR.SOP.V141.260114.STD_H`) | 14 Jan 2026 | `43043bc0 37d3884a ef0cc88c` | `DE4453F2728293C3A5B3026051FB` |

---

## 2. eMMC Dump Inspection & Xgpro ISP Builder (`igas_emmc_isp_tool.py`)

```cmd
:: Parse full MBR + 11 Extended EBR partitions and inspect p8 (misc) BCB flags
python igas_emmc_isp_tool.py inspect-userdata UserData.BIN

:: Inspect Telechips BOOT1 header (0x000) + DRAM init (0x200) and extract pure lk.rom (0xC00)
python igas_emmc_isp_tool.py extract-lk BOOT1.BIN -o lk.rom

:: Build 64KB-aligned Xgpro Multiple-Partition chunks while preserving EBRs & splash
python igas_emmc_isp_tool.py build-xgpro ^
    --userdata UserData.BIN ^
    --system 07_system_MES_NO_QB.ext4 ^
    --recovery 04_recovery_MES.img ^
    --clean-data p3_clean.ext4 ^
    --clean-cache p5_clean.ext4 ^
    --clean-qbdata p11_clean.ext4 ^
    --out-dir .\XGPRO_READY_TO_FLASH
```

---

## 3. KOR → MES Region Conversion & QuickBoot Loop Fix

Cross-flashing unmodified Middle East (`MES`) `system.ext4` onto a Korean (`KOR`) unit triggers an endless ~3-minute reboot loop (`Preparing Quick Boot Image -> extract_qb_data -> reboot`) due to two mechanisms:
1. **`ro.QB.enable=1`** in stock `MES` conflicts with the factory Korean `mmcblk0boot0` (`lk.rom`) hibernate handshake.
2. Partition **`p8 (misc)`** retains a persistent `boot-recovery --extract_qb_data_only` command block.

**Verified Solution (100% Stable on `IG.MES.SOP.V142.250616.STD_H` + Maps `MES.18.50.53.021.301.0`):**
- Keep factory **`BOOT1` / `BOOT2` (`lk.rom`) untouched** (zero hard-brick risk and native KOR PCB/DRAM initialization).
- Patch `ro.QB.enable=0` inside `MES system.ext4` (`p2`), flash matching `MES boot.img` (`p1`) and `MES recovery.img` (`p6`), zero out `p8 (misc)`, and format `p3 (data)`, `p5 (cache)`, and `p11 (qb_data)`.

See the full step-by-step guide and verified PCB solder map in **[`docs/EMMC_ISP_UNBRICK_AND_MES_CONVERSION.md`](docs/EMMC_ISP_UNBRICK_AND_MES_CONVERSION.md)**.

---

## Supported Vehicles & Hardware
- **Hyundai Grandeur IG / Azera (2017–2019)** — Mobis Standard Gen5 (`iGAS` / `IGAH`, `Telechips TCC8931`, PCB `D_AUDIO+ MAIN_DUAL` `M3042001513` / `M3042001252F`).

## References
- [Hyundai Head Unit ZipCrypto Research — xakcop](https://xakcop.com/post/hyundai-hack/)
- [How I Hacked my Car — Programming With Style](https://programmingwithstyle.com/posts/howihackedmycarpart5/)
- [bkcrack — ZipCrypto known-plaintext attack](https://github.com/kimci86/bkcrack)

## Disclaimer
For educational, research, and personal vehicle repair purposes only. Always create a verified full eMMC backup (`BOOT1`, `BOOT2`, `ECSD`, and `UserData`) before modifying any partition.
