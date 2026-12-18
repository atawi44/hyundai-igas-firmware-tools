<div align="center">

**🌐 Language / اللغة:** **English** | **[العربية 🇸🇦](KOR_TO_MES_CONVERSION_GUIDE_AR.md)**

</div>

---

# Safe KOR → MES Region Conversion & Arabic Localization Guide (Software-Only, Zero Disassembly)
## Hyundai Mobis Standard Gen5 Navigation (`iGAS` / `Telechips TCC8931`)

This is the **primary software-only guide** for converting a working Korean-market (`KOR`) **Hyundai Grandeur IG (2018–2019)** Standard Gen5 head unit to full **Middle East (`MES`)** firmware:
- Full **Arabic & English** system interface and keyboard
- **Middle East (GCC) FM/AM radio** frequency stepping
- **Official Middle East Navigation & Maps** (`STD5M.MES.HMC` / `MES.18.50.53...`)
- **No dashboard disassembly, no soldering, no eMMC programmer, and ZERO bootloops** when followed in order!

> [!NOTE]
> Already flashed an unpatched `system.ext4` (`ro.QB.enable=1`) and got stuck in a 3-minute reboot loop (`Preparing Quick Boot Image`)? Go to the separate recovery runbook: **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK.md`](BOOTLOOP_EMMC_ISP_UNBRICK.md)**.

---

## 1. Prerequisites & Compatibility Check

1. **Verify Your Head Unit Platform:**
   * Go to **Settings → General → SW Info**.
   * Your Korean unit must be a **Standard-class Gen5 (`STDGEN5` / `iGAS` or `IGAH`)** running on `Telechips TCC8931` (Android `4.2.2`), e.g. `IG.KOR.SOP...STD_H` or `HYUNDAID.KOR.SOP.V141.260114.STD_H`.
   * *Do NOT apply this guide to wide-screen Gen5W units.*
2. **What You Need:**
   * A Windows laptop with **Python 3.8+**, **[Android Platform Tools (`adb`)](https://developer.android.com/tools/releases/platform-tools)**, **[7-Zip](https://www.7-zip.org/)**, and **[bkcrack](https://github.com/kimci86/bkcrack)**.
   * A **USB data cable** to connect your laptop to the car's center-console Media USB port (or a Wi-Fi hotspot on your laptop/phone for Wi-Fi ADB).
   * An **SD card (16 GB or 32 GB, FAT32)** for partition backups, staging firmware images, and loading Middle East maps.
   * Official **Middle East Azera (`2017_19_Azera_ME`, compatible with 2018–2019 Grandeur IG)** Standard Gen5 update package downloaded via **Hyundai Navigation Updater**.

> [!WARNING]
> **Features Lost After Region Conversion:** Switching from `KOR` to `MES` permanently disables Korea-exclusive services (**Korean DMB TV**, **Korean Bluelink / KT LTE Telematics**, and **TPEG**). Keep your Step 4 partition backups safe so you can revert to `100%` stock `KOR` at any time.

---

## 2. Step 1 — Decrypt & Patch the Middle East Firmware on Your PC

1. Locate `update_package.zip` inside your downloaded Middle East package (`2017_19_Azera_ME\STDGEN5\...\system\update_package.zip`).
2. Decrypt and unpack `update_package.zip` using [`hyundai_crack.py`](../hyundai_crack.py):
   ```cmd
   python hyundai_crack.py path\to\update_package.zip
   :: Tip: For IG.MES.SOP.V142.250616.STD_H, you can paste known keys immediately:
   :: 7c629412 1b648727 7125c267
   ```
   This extracts `boot.img`, `recovery.img`, and `system.ext4` into `update_extracted\`.
3. **CRITICAL — Patch `system.ext4` to Disable QuickBoot (`ro.QB.enable=0`):**
   Unmodified `MES` firmware ships with `ro.QB.enable=1`, which conflicts with the Korean factory bootloader (`lk.rom`) and causes a 3-minute reboot loop. Run [`patch_mes_system.py`](../patch_mes_system.py) on Windows/macOS/Linux (no Linux mount required):
   ```cmd
   python patch_mes_system.py update_extracted\system.ext4 -o 07_system_MES_NO_QB.ext4
   ```
4. Copy these **3 files** to the root of your FAT32 **SD card**:
   * `07_system_MES_NO_QB.ext4` (`452,984,832 bytes` — **patched with `ro.QB.enable=0`**)
   * `boot.img` (`10,717,184 bytes` — from `MES update_extracted\`)
   * `recovery.img` (`12,068,864 bytes` — from `MES update_extracted\`)

---

## 3. Step 2 — Enter Engineering Mode & Enable ADB on the Car

Why ADB? The head unit's UI updater (`HKMC_SwUpdate`) enforces both a 2048-bit Mobis RSA signature check and a strict region/model check (`hyundaiD_kr` vs `ig_me`). Connecting via ADB and using Mobis's built-in root binary bypasses all UI region restrictions cleanly.

### 3.1 Enter Engineering Mode
1. On the head unit, open **Settings (설정) → General (일반) → SW Info / Update (SW 정보)**.
2. On the row containing the **Update (업데이트)** button, tap **5 times to the left** of the Update button, then **2 times to the right** of the Update button (within 10 seconds).
3. Enter the Engineering Mode PIN:
   * **`0567`** (for 2025/2026 firmware such as `V141` / `V142`)
   * **`2306`** (for older `V119` firmware)

### 3.2 Turn On ADB (Two Methods)
* **Option A — Direct Menu (`Module Info` / `Wi-Fi ADB`):**
  * Navigate to **Module Info → ADB Setting** and switch on **ADB USB** (connect laptop to the console Media USB port), **OR** connect the head unit to the same Wi-Fi hotspot as your laptop and enable **ADB TCP / Wi-Fi ADB** (`adb connect <HEAD_UNIT_IP>:5555`).
* **Option B — `Factory Test` Diagnostic Commands (Fallback):**
  * Open **Diagnosis → Factory Test** (ensure it is *Factory Test*, not *DTC*).
  * In the command input box, send these 3 hex commands **one by one** (uppercase with a single space):
    1. `0A 01` → press **SEND** *(enters Factory Mode)*
    2. `65 01` → press **SEND** *(enables USB Debugging / `adbd`)*
    3. `0A 02` → press **SEND** *(exits Factory Mode while keeping ADB active)*

Verify connection from your laptop terminal:
```cmd
adb devices -l
```
You should see `daudioplus_hyundaiD_kr` (or `daudioplus`) listed as `device`.

---

## 4. Step 3 — Escalate to Root (`amossu`) & Take a Full Stock Backup

Insert your FAT32 SD card into the head unit's SD slot, open `adb shell`, and gain root via `/system/bin/amossu` (a factory `setuid-root` binary included in stock Korean firmware):

```sh
adb shell
/system/bin/amossu
id
# Must display: uid=0(root) gid=0(root)
```

### Mandatory Backup of Your Original Korean Partitions
Run every command below and confirm no errors appear:
```sh
mkdir -p /mnt/ext_sdcard/backup_kor

# Verify your SD card mount path first (usually /mnt/ext_sdcard or /storage/sdcard1)
df | grep sdcard

dd if=/dev/block/mmcblk0boot0               of=/mnt/ext_sdcard/backup_kor/boot0_lk.bin    bs=1M
dd if=/dev/block/platform/bdm/by-num/p1     of=/mnt/ext_sdcard/backup_kor/p1_boot.img     bs=4M
dd if=/dev/block/platform/bdm/by-num/p2     of=/mnt/ext_sdcard/backup_kor/p2_system.ext4  bs=4M
dd if=/dev/block/platform/bdm/by-num/p6     of=/mnt/ext_sdcard/backup_kor/p6_recovery.img bs=4M
dd if=/dev/block/platform/bdm/by-num/p8     of=/mnt/ext_sdcard/backup_kor/p8_misc.bin     bs=1M
sync
ls -la /mnt/ext_sdcard/backup_kor/
```
*(Verify `p2_system.ext4` is `452,984,832` bytes and `p1`/`p6`/`boot0` are `16,777,216` bytes each. Copy `backup_kor` to your laptop before flashing if possible!)*

---

## 5. Step 4 — Flash Patched Middle East Firmware (Zero-Bootloop Procedure)

> [!CAUTION]
> **Golden Rules Before Running `dd`:**
> 1. **Keep the car engine running (or ignition ON with stable battery voltage)** so power never drops mid-write.
> 2. **NEVER touch `/dev/block/mmcblk0boot0` (`lk.rom`)!** Stock Korean `boot0` stays `100%` untouched — this guarantees **0% hard-brick risk**.
> 3. **DOUBLE-CHECK you are flashing `07_system_MES_NO_QB.ext4` (`ro.QB.enable=0`)** and NOT the unpatched `system.ext4`!
> 4. **Always flash `boot.img` (`p1`) alongside `system` (`p2`)** — Korean `boot.img` bind-mounts `/part2/app` over `/system/app`, which hides MES apps if `p1` is not updated.

Inside your `uid=0(root)` `adb shell`, run:

```sh
# 1. Write patched Middle East system (ro.QB.enable=0) -> p2
dd if=/mnt/ext_sdcard/07_system_MES_NO_QB.ext4 of=/dev/block/platform/bdm/by-num/p2 bs=4M
sync

# 2. Write Middle East kernel/ramdisk -> p1
dd if=/mnt/ext_sdcard/boot.img of=/dev/block/platform/bdm/by-num/p1 bs=4M
sync

# 3. Write Middle East recovery -> p6
dd if=/mnt/ext_sdcard/recovery.img of=/dev/block/platform/bdm/by-num/p6 bs=4M
sync

# 4. Clear any recovery BCB commands in p8 (misc) & wipe QuickBoot data (p11)
dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p8  bs=64k count=1
dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p11 bs=1M  count=4
sync

# 5. Schedule a clean Factory Reset (/data + /cache wipe) via MES Recovery & reboot
echo "boot-recovery" > /dev/block/platform/bdm/by-num/p8
mkdir -p /cache/recovery
printf -- "--wipe_data\n--locale=ar_EG\n" > /cache/recovery/command
sync
reboot recovery
```

### What Happens Next:
1. The unit reboots into **MES Recovery**, automatically formats `/data` (`p3`) and `/cache` (`p5`) cleanly (clearing incompatible Korean settings databases), clears `p8 (misc)`, and reboots into Android.
2. **First Cold Boot takes ~2 to 5 minutes** on the Hyundai logo while Android builds `dalvik-cache` for all Middle East apps. Subsequent boots take ~20–25 seconds.
3. The screen boots straight into the **Arabic / Middle East interface (`IGAS.S5AMC.ME`)** with zero QuickBoot loops!

---

## 6. Step 5 — Load Official Middle East Maps (and Optional Native Finalization) on the SD Card

Because the OS partitions do not contain map data, tapping **MAP / NAV** right after flashing will display:
> `Navigation unavailable. Please update your system.`

You have **two clean options** using your FAT32 `32 GB` SD card prepared by **Hyundai Navigation Updater** (`2017_19_Azera_ME`):

* **Option A (Maps Only — Keeps No-QuickBoot Cold Boot):**
  1. Copy the map folders (`LGENavi` / `ANC` / map data directories) to the root of the SD card and **delete/omit the `STDGEN5` folder**.
  2. Insert the SD card — **Navigation & Arabic voice guidance launch immediately!**

* **Option B (Verified On-Car Full Native MES Finalization — Updates `lk.rom` & `MICOM`):**
  1. Copy the **entire** `2017_19_Azera_ME` package (including `STDGEN5` + Maps) onto the SD card.
  2. With the **engine running** (never turn off power during this step!), insert the SD card and tap **Update** on the screen.
  3. Because your unit now identifies as `daudioplus_ig_me` and already has **`MES recovery` (`p6`)** installed, `MES recovery` safely executes `write_bootloader("mmcblk0boot0", "lk.rom")`, updates `MICOM` (`IG.MES.293...`), `system`, `snapshot`, and activates native **QuickBoot (`ro.QB.enable=1`)** with **zero bootloops**!

---

## 7. Future Official Hyundai Updates

* **Once you have completed `Option B` above** (full native MES update via `MES recovery`), your head unit's bootloader (`lk.rom`), `MICOM`, and OS partitions are **100% native Middle East (`IG.MES`)** — meaning future official Hyundai Navigation Updater SD updates (`Map` + `System`) install normally via the screen's **Update** button.
* **If you stayed on `Option A` (still running stock KOR `lk.rom`):** Map-only SD updates (`LGENavi`) are `100%` safe anytime. Do not run an official System Update unless `MES recovery` (`p6`) is installed and the engine is kept running throughout.
