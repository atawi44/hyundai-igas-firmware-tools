<div align="center">

**🌐 Language / اللغة:** **English** | **[العربية 🇸🇦](FIRMWARE_ANALYSIS_AR.md)**

</div>

---

# Firmware Reverse Engineering Report: `STDGEN5\kor\hyundaiD`

This report provides a verified, low-level technical examination of the Hyundai Mobis Standard Gen5 (`iGAS` / `IGAH`) navigation firmware package located inside `STDGEN5\kor\hyundaiD\` for **Hyundai Grandeur IG (2018–2019)**.

---

## 📁 Directory Structure Overview

The `hyundaiD` directory contains the full OTA firmware bundle for Standard Gen5 head units running **Android 4.2.2** on a **Telechips TCC8931** SoC:

```text
STDGEN5\kor\hyundaiD\update\
├── info.ini                     # RSA-2048 encrypted SHA-512 metadata signature (256 bytes)
├── update.ini                   # Plaintext update instruction sheet
├── checksum                     # SHA-512 cryptographic hashes for all update files
│
├── system\                      # System OS update payload
│   ├── update_package.zip       # ZipCrypto-encrypted outer container (266,142,893 bytes)
│   ├── qb_data.sparse.img       # QuickBoot data sparse image (5.3 MB)
│   ├── vr.inf                   # Voice Recognition (VR) configuration
│   ├── vr.md5                   # MD5 hash of the voice recognition bundle
│   └── vr.sha                   # SHA hash of the voice recognition bundle
│
├── gps\                         # Global Positioning System module update
│   ├── gps.inf                  # GPS metadata definition
│   └── gps_module.bin           # GPS firmware binary (561.7 KB)
│
├── micom\                       # Vehicle Microcontroller (MICOM) updates (IG & IG Hybrid)
│   ├── ig\
│   │   ├── micom.inf
│   │   └── micom_sw.bin
│   └── ighev\
│       ├── micom.inf
│       └── micom_sw.bin         # MICOM software binary (1.0 MB)
│
└── modem\                       # Qualcomm MDM9615 Baseband updater files (KT LTE)
    ├── partition.mbn            # Flash partition table
    ├── sbl1.mbn                 # Secondary Bootloader 1
    ├── sbl2.mbn                 # Secondary Bootloader 2
    ├── rpm.mbn                  # Resource Power Manager firmware
    ├── appsboot.mbn             # Modem-side Apps bootloader (lk)
    ├── boot-oe-msm9615.img      # Modem Linux kernel image
    ├── 9615-cdp-image-*.yaffs2  # Base modem rootfs (YAFFS2 filesystem)
    ├── 9615-cdp-usr-*.yaffs2    # Base modem usrfs (YAFFS2 filesystem)
    ├── dsp1_D_KT.mbn            # DSP modem images for KT Network (South Korea)
    ├── dsp2_D_KT.mbn
    ├── dsp3_D_KT.mbn
    ├── NPRG9x15.hex             # Qualcomm flash programmer hex
    ├── modem.inf                # Modem partition list definitions
    └── modem_version.txt        # Plaintext modem version strings
```

---

## ⚙️ Plaintext Configuration Sheet (`update.ini`)

The file `update.ini` governs the update orchestration processed by the Android `HKMC_SwUpdate` application.

### Key Properties
| Property | Value | Description |
| :--- | :--- | :--- |
| `CONFIG_PRODUCT_MODEL_TYPE` | `1` | Denotes Standard Gen5 system type. |
| `CONFIG_PRODUCT_SW_VERSION` | `HYUNDAID.KOR.0000.V141.260114` | Target software version (built Jan 14, 2026). |
| `CONFIG_SYSTEM_UPDATE_TYPE` | `1` | Enables complete System OS update sequence. |
| `CONFIG_MODEM_UPDATE_TYPE` | `1` | Triggers Qualcomm LTE modem flash. |
| `CONFIG_GPS_UPDATE_TYPE` | `1` | Triggers GPS module firmware update. |
| `CONFIG_MICOM_UPDATE_TYPE` | `1` | Triggers Microcontroller (`MICOM`) update. |
| `VENDOR_CODE` | `1` | Vendor mapping (`0` = Kia, `1` = Hyundai). |

### Partition Update Flag Array
The installation array specifies which hardware sub-modules are updated for `$hyundaiD_KOR`:
```ini
// 1.SYSTEM  2.DAB  3.MODEM  4.GPS  5.DMB  6.EXT.KEYBOARD  7.HDRADIO  8.SXM  9.EXT.CDP  10.MICOM
$hyundaiD_KOR : {1, 0, 1, 1, 0, 0, 0, 0, 0, 1}
```

### User Data Backup List
During a normal OTA update, the system preserves preferences and states for the following packages:
* **Bluelink / Telematics:** `com.hkmc.telematics`, `com.hkmc.telematics.app.ev`, `com.hkmc.telematics.app.phev`
* **Navigation App:** `com.mnsoft.navi`
* **Connectivity & Media:** `com.android.bluetooth`, `com.SoundHound`, `com.daudio.av.app.cmmb`
* **System Utilities & Settings:** `com.android.settings`, `com.android.providers.contacts`, `com.hkmc.system.app.homesetting`
* **Voice Assistant & Keyboards:** `com.Kakaoi` (Kakao i), `com.android.inputmethod.korean`, `com.android.inputmethod.latin`

---

## 🔒 Deep-Dive Analysis of `system\update_package.zip`

### Inner Container Files
Inspecting `update_package.zip` (`266,142,893 bytes`):
* **`otacerts.zip`** (`1,203 bytes` uncompressed / `1,215 bytes` encrypted): Contains `daudio.x509.pem`, the X.509 certificate matching `/res/keys` in Recovery.
* **`update.zip`** (`266,141,312 bytes` uncompressed / `266,141,324 bytes` encrypted): Signed Android OTA archive containing `lk.rom`, `boot.img`, `recovery.img`, `splash.img`, and `system.ext4`.

### ZipCrypto Encryption Header Analysis
```text
File name:         update.zip
Uncompressed size: 266141312 bytes
Compressed size:   266141324 bytes
Compression type:  0 (Stored / Uncompressed)
Flag bits:         0x9 (Bit 0 = Encrypted; Bit 3 = Data Descriptor present)
```
> [!IMPORTANT]
> The difference between `Compressed size` and `Uncompressed size` is **exactly 12 bytes** — the unmistakable 12-byte encryption header of **Traditional PKWARE ZipCrypto**.
>
> Because `otacerts.zip` has a predictable 10-byte ZIP local header (`50 4B 03 04 ...`) plus a known 2-byte MS-DOS modification date, `bkcrack` recovers the 3 internal 32-bit keys (**`43043bc0 37d3884a ef0cc88c`** for `V141 KOR`) and decrypts the entire archive without needing the password first.

---

## 🛠️ Extracted System OS Partition (`system.ext4`)

The extracted Linux `ext4` image (`system.ext4` = **`452,984,832 bytes` / exact `432.00 MiB`**, `4096`-byte blocks, `256`-byte inodes) maps to eMMC partition **`p2`**.

### Key Root Structure Inside `system.ext4`
```text
system.ext4 (p2 - 432 MiB)
├── app2\                      # Secondary system APKs (note: KOR mounts main apps from p10 /part2/app!)
│   ├── HKMC_Climate.apk       # Vehicle HVAC / climate display service
│   └── Settings.apk           # Head unit settings UI
├── bin\
│   └── amossu                 # Factory setuid/setgid root binary (mode 06755, uid=0, gid=0)
├── framework\                 # Core Dalvik libraries and resources
│   ├── framework-res.apk      # Base Android resources (KOR has en/ko only; MES adds ar/ar-EG)
│   ├── hkmc-res.apk           # Hyundai/Kia UI resource package
│   ├── automotive.jar         # Proprietary vehicle bus interfaces
│   ├── automotive-service.jar # High-level vehicle system services (5.4 MB)
│   └── com.infobank.jar       # Telematics / Infobank integration library
├── onebin\                    # Chassis-specific property overrides
│   ├── ig_kr\                 # Grandeur IG Gasoline/Diesel (IGAS)
│   └── ighev_kr\              # Grandeur IG Hybrid (IGAH)
├── key_3000000.psr            # Hardware panel key mapping config
├── key_921600.psr
└── build.prop                 # Primary Android system properties
```

### Multi-Variant Overrides (`onebin/`)
Depending on the chassis type (`IG` vs `IG HEV`), the unit loads overriding properties from `onebin/*/mobis.prop`:
* **`ighev_kr/mobis.prop` (Grandeur IG Hybrid — `IGAH`):**
  ```properties
  ro.product.name=ighev_kr
  ro.product.device=daudioplus_ighev_kr
  ro.product.vehicleinfo1=IGAH
  ro.product.opt.hybrid_vr=true
  ro.daudio.telematics.features=1111001111011111111011
  ```
* **`ig_kr/mobis.prop` (Grandeur IG Gasoline/Diesel — `IGAS`):**
  ```properties
  ro.product.name=ig_kr
  ro.product.device=daudioplus_ig_kr
  ro.product.vehicleinfo1=IGAS
  ro.product.opt.hybrid_vr=true
  ro.daudio.telematics.features=1110001111111111111011
  ```
*(Note: Both `ig_kr` and `ighev_kr` set `ro.product.opt.hybrid_vr=true` in `V141`; the primary distinguishing property is `ro.product.vehicleinfo1` = `IGAS` vs `IGAH` and bit 3 of `ro.daudio.telematics.features`).*

### Double-SHA512 Archive Password Derivation
Mobis derives the `update_package.zip` password by concatenating **10 exact keys** from `build.prop` (note that `language` and `region` are two separate properties):
1. `ro.product.model=daudioplus`
2. `ro.product.brand=hyundai`
3. `ro.product.name=hyundaiD_kr`
4. `ro.product.device=daudioplus_hyundaiD_kr`
5. `ro.product.board=daudio`
6. `ro.product.cpu.abi=armeabi-v7a`
7. `ro.product.cpu.abi2=armeabi`
8. `ro.product.manufacturer=mobis`
9. `ro.product.locale.language=ko`
10. `ro.product.locale.region=KR`

Computing `SHA512_UPPER(SHA512_UPPER(concatenated_string))[10:38]` yields the exact 28-character password:
👉 **`DE4453F2728293C3A5B3026051FB`**

---

## 🔍 Bootloader Subsystem Analysis (`lk.rom` & `mmcblk0boot0`)

Static binary analysis of `lk.rom` (`443,612 bytes` in `KOR V141`, `452,116 bytes` in `MES V142`) and a physical hardware dump of `mmcblk0boot0` (`BOOT1.BIN`) revealed the exact boot architecture:

### 1. Raw `mmcblk0boot0` (`BOOT1.BIN`) Memory Map
Unlike a raw partition write, `lk.rom` is **not** placed at offset `0x0` of `mmcblk0boot0`:
* **`0x000000 .. 0x0001FF` (512 B):** Telechips Boot Header (`target=0x82000000`, `init_len=0x9B8`, `lk_len=0x6C4DC`).
* **`0x000200 .. 0x000BB7` (2,488 B):** Board-specific DRAM & clock initialization stage (`dram.rom`).
* **`0x000C00 .. 0x06D0DB` (443,612 B):** Unencrypted **`lk.rom`** Little Kernel payload.

### 2. Why Button Combos & `fastboot` Fail to Trigger on Bricked Units
At power-on, `lk.rom` checks three distinct hardware/console triggers:
```text
[DEBUG] U-Boot Recovery Button pushed ....
###### TCC GPIOF-26-27 (%d)-(%d) #######
[cleinsoft aboot] %s GPIO_BOOT_OK low for fastboot mode!
Enter Any Key goto FASTBOOT_MODE
```
* **Recovery (`GPIOF[26]` / `GPIOF[27]`):** Front-panel fascia buttons on Mobis Gen5 units route through the external **`MICOM`** microcontroller rather than directly to SoC GPIOs—so pressing front-panel combos does not pull `GPIOF 26/27` low.
* **Fastboot (`SIGBYAHONG_FASTBOOT_LINUX_TCC893X_V2.000`):** Fastboot only activates if `p1 (boot)` is missing/corrupt (`Reverting to fastboot mode`), if hardware pin **`GPIO_BOOT_OK`** is pulled low on the PCB, or if a key is sent over the internal **UART serial console** (`Enter Any Key goto FASTBOOT_MODE`). Because `p1` remains valid during a QuickBoot loop, the unit never drops into fastboot over USB.

### 3. `KOR lk.rom` vs `MES lk.rom` — The Missing QuickBoot Engine
Comparing the two `lk.rom` binaries directly explains why `ro.QB.enable=1` loops endlessly under the Korean bootloader:
* **`MES lk.rom` (`452,116 B`):** Contains the full QuickBoot hibernate loader (`QB: Start Loading QuickBoot Image!!!`, `snapshot_boot...`, `QuickBoot Image Size[%dMB]`).
* **`KOR lk.rom` (`443,612 B`):** Contains **0 occurrences** of the `QuickBoot` snapshot loader strings—it physically lacks the QuickBoot resume implementation!

### 4. Built-in Telechips FWDN Protocol Engine
`lk.rom` embeds Telechips' **FWDN (Firmware Downloader)** protocol handlers (`0x6155E` / `0x622F0`):
* `===== FWDN Session Start! =====`
* `[FWDN\t] Write Code Completed`
* `fwdn_mmc_update_bootloader`

---

## 🔏 Two-Stage Cryptographic Verification (`HKMC_SwUpdate` vs `Recovery`)

Reverse engineering both Android userland and the Recovery ramdisk (`sbin/recovery`) proved that Mobis uses **two completely separate 2048-bit RSA keys** across two stages:

1. **Stage 1 — Android UI (`HKMC_SwUpdate.odex`):**
   * Uses a hardcoded RSA-2048 public key (`e=3`, modulus starting `d5007f09...`) to decrypt `info.ini` (`RSA/None/PKCS1Padding`) and verify `SHA-512` hashes, **plus** checks region/device compatibility (`hyundaiD_kr` vs `ig_me`).
2. **Stage 2 — Recovery (`sbin/recovery` + `otacerts.zip` / `/res/keys`):**
   * Verifies the whole-file SignApk signature at the end of `update.zip` against `/res/keys` (which matches `daudio.x509.pem` inside `otacerts.zip`, modulus starting `a4b3e938...`):
     * **Subject / Issuer:** `C=KR, ST=Gyeonggi-Do, L=Yongin-Si, O="Hyundai Mobis Co., Ltd.", OU=Multi SW Flatform Engr, CN=Daudio, emailAddress=bslim@mobis.co.kr` *(note Mobis's literal typo `Flatform` in the certificate `OU`!)*
     * **Validity:** `Apr 7, 2015` – `Aug 23, 2042` (`sha1WithRSAEncryption`, RSA 2048-bit).

Because Stage 1 enforces region matching in Java and Stage 2 verifies against the *currently installed* `/res/keys`, re-signing `update.zip` with a custom key always fails—whereas escalating to root via `/system/bin/amossu` over **ADB** bypasses both gates cleanly.

---

## 📦 Navigation Map Packages (`BIN\G40\*.npkg`)

Inside the SD-card navigation package (`BIN\G40\`, e.g., `oem_std5_ecn_kmc.npkg`, `34.6 MB`):
* **Magic Bytes:** `50 52 4E 4D` (ASCII: **`PRNM`**)
* **Header Metadata:** Contains plaintext build timestamps (e.g., `2025/07/02 17:05:55`).
* **Role:** Proprietary navigation rendering and resource bundles loaded dynamically from the external SD card by `com.mnsoft.navi`.
