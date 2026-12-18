<div align="center">

**🌐 Language / اللغة:** **English** | **[العربية 🇸🇦](BOOTLOOP_EMMC_ISP_UNBRICK_AR.md)**

</div>

---

# Emergency Unbrick Guide: Fixing the 3-Minute QuickBoot Loop via 1-Bit eMMC ISP (`XGecu T48`)
## Hyundai Mobis Standard Gen5 Navigation (`iGAS` / `Telechips TCC8931`)

> [!IMPORTANT]
> **Who needs this guide?**
> **ONLY** users whose head unit is **already bricked / trapped in an endless reboot loop** (`Preparing Quick Boot Image -> Making Quickboot Image -> extract_qb_data -> Reboot`) with ADB inaccessible!
>
> **If your Korean head unit is currently working normally**, you do **NOT** need an eMMC programmer or any soldering — follow **[`docs/KOR_TO_MES_CONVERSION_GUIDE.md`](KOR_TO_MES_CONVERSION_GUIDE.md)** instead for a 15-minute software-only conversion!

---

## 1. Root Cause of the 3-Minute QuickBoot Bootloop

Forensic analysis of a full 8 GB eMMC dump from a bootlooping `2019 Grandeur IG` (`D_AUDIO+ MAIN_DUAL`, `P/N: M3042001513`) revealed **two combined causes**:

1. **QuickBoot Handshake Mismatch (`ro.QB.enable=1`):**
   Unmodified Middle East (`MES V142`) firmware ships with `ro.QB.enable=1` while the stock Korean bootloader (`mmcblk0boot0` / `lk.rom`) expects `ro.QB.enable=0`. Upon booting into Android, the system triggers `Making Quickboot Image` and reboots into recovery to extract `qb_data`, failing the KOR bootloader resume check every ~3 minutes.
2. **Stuck Bootloader Control Block (BCB) in `p8 (misc)`:**
   Once triggered, QuickBoot writes the following raw command string into partition `p8 (misc)` at byte offset `0x40814000`:
   ```text
   boot-recovery
   --extract_qb_data_only
   --locale=en_US
   ```
   Until `p8 (misc)` is zeroed out, the bootloader is forced back into recovery on every power cycle even if `system` (`p2`) is replaced.

### Why Stock Korean `BOOT1` (`lk.rom`) Is Left Untouched
Raw `mmcblk0boot0` (`BOOT1.BIN`, 16 MB) does **not** begin with `lk.rom` at offset `0x0`:
* `0x000000 .. 0x0001FF`: Telechips Boot Header (`target=0x82000000`, `init_len=0x9B8`, `lk_len=0x6C4DC`)
* `0x000200 .. 0x000BB7`: Board-specific DRAM & clock initialization stage (`2,488 bytes`)
* `0x000C00 .. 0x06D0DB`: Stock Korean `lk.rom` (`443,612 bytes`, SHA-256: `399ad4150d12bf6323ae59579ea2a3c1a3518ab4042f7aab96506979d80b635e`)

Writing a standalone `MES lk.rom` (`452,116 bytes`) directly to `BOOT1` overwrites the Telechips header and DRAM init stage, causing an immediate dead-boot (hard brick). Keeping `BOOT1/BOOT2` untouched while patching `ro.QB.enable=0` in `MES system.ext4` and zeroing `p8 (misc)` yields a 100% stable cold boot with **zero hard-brick risk**.

---

## 2. Exact eMMC Partition Table (MBR + Extended EBR)

The 8 GB eMMC (`7,818,182,656 bytes` User Area) uses an **MBR + 11 Extended EBRs** layout (no GPT). Most partitions sit at a `+0x4000` (`16 KB`) offset relative to `64 KB` boundaries:

| Partition | Mount / Role | Start Byte (Hex) | End Byte (Hex) | Size | Preceding EBR |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `boot0` | `BOOT1` (`Header + DRAM + lk.rom`) | `0x00000000` | `0x00FFFFFF` | `16.00 MB` | Hardware Partition |
| `boot1` | `BOOT2` (Mirror of `BOOT1`) | `0x00000000` | `0x00FFFFFF` | `16.00 MB` | Hardware Partition |
| **`p1`** | `boot` (Android Kernel + Ramdisk) | `0x000004000` | `0x001003FFF` | `16.00 MB` | Primary MBR `[0]` |
| **`p2`** | `/system` (`ext4`) | `0x001004000` | `0x01C003FFF` | `432.00 MB` | Primary MBR `[1]` |
| **`p3`** | `/data` (`ext4`) | `0x01C004000` | `0x038003FFF` | `448.00 MB` | Primary MBR `[2]` |
| **`p5`** | `/cache` (`ext4`) | `0x038008000` | `0x03F007FFF` | `112.00 MB` | `0x038004000` |
| **`p6`** | `recovery` (Raw Recovery Image) | `0x03F00C000` | `0x04000BFFF` | `16.00 MB` | `0x03F008000` |
| **`p7`** | `splash` (Boot Logo BMP) | `0x040010000` | `0x04080FFFF` | `8.00 MB` | `0x04000C000` |
| **`p8`** | `misc` (Bootloader Control Block) | `0x040814000` | `0x040C13FFF` | `4.00 MB` | `0x040810000` |
| **`p9`** | `tcc` (`tcc_klog`) | `0x040C18000` | `0x041017FFF` | `4.00 MB` | `0x040C14000` |
| **`p10`** | `snapshot` (QuickBoot Image) | `0x04101C000` | `0x04D01BFFF` | `192.00 MB` | `0x041018000` |
| **`p11`** | `/qb_data` (`ext4`, 64K-aligned) | `0x04D020000` | `0x05101FFFF` | `64.00 MB` | `0x04D01C000` |
| **`p12`** | `/storage/upgrade` (`ext4`) | `0x051024000` | `0x071023FFF` | `512.00 MB` | `0x051020000` |
| **`p13`** | `/storage/mymusic_actual` (`ext4`) | `0x071028000` | `0x149027FFF` | `3456.00 MB` | `0x071024000` |
| **`p14`** | `/storage/vr` (`ext4`) | `0x14902C000` | `0x1BC02BFFF` | `1840.00 MB` | `0x149028000` |
| **`p15`** | `/storage/log` (`ext4`) | `0x1BC030000` | `0x1D1FFFFFF` | `351.81 MB` | `0x1BC02C000` |

---

## 3. Verified 1-Bit eMMC ISP Pinout (`D_AUDIO+ MAIN_DUAL` — `M3042001513`)

**Required Hardware:** `XGecu T48 [TL866-3G]` programmer + `XGecu EMMC_ISP (VER 1.00 / 2024 VER 2.00)` green adapter board with its 10-wire black ribbon cable shortened to **`8–10 cm`** *(do NOT use the rainbow SPI ISP cable)*.

![Verified eMMC ISP Pinout](images/D_AUDIO_PLUS_MAIN_DUAL_ISP_PINOUT.png)

| Signal | Green Adapter Pin (`VER 2.00` Right-to-Left) | Verified PCB Solder Point |
| :---: | :---: | :--- |
| **`VCC (2.8V)`** | Pin `1` (`VCC`) | Top pad of black ferrite **`F300`** (between `C947` & `R339`) |
| **`VCCQ (1.8V)`** | Pin `2` (`VCCQ`) | Exposed round **gold via** directly above `R310`/`R313` (below `'I'` in `MAIN`) |
| **`GND`** | Pins `3` & `5` (`Gnd`) | 5-via silver ground pad near `C205`/`CN1100` *(keep `Gnd-CLK-Gnd` ribbon unsplit)* |
| **`CLK`** | Pin `4` (`CLK`) | Standalone exposed round **gold via** above `C325` (between `R300` & `C303`) |
| **`CMD`** | Pin `6` (`CMD`) | Exposed round **gold via (`★`)** above `C314` (`0 Ω` continuity to `R310` bottom pad) |
| **`DAT0 (D0)`** | Pin `10` (`D0`) | Right-side pad of the **middle horizontal resistor** (2nd of 3) left of crystal `X300` |
| `D3, D2, D1` | Pins `7, 8, 9` | **Do not connect** — cut or insulate exposed wire tips! |

> [!CAUTION]
> **Strict Power Isolation:** Keep the **12V external vehicle/bench harness completely disconnected**! The programmer powers the eMMC chip directly (`2.8V` / `1.8V`) while the Telechips SoC stays unpowered (`0V`). Check for shorts with a multimeter before plugging in USB.

---

## 4. `Xgpro v13.16` Setup & Flashing Workflow

### 4.1 Adapter Profile Quirk (`VER 2.00`)
The 2024 `EMMC_ISP VER: 2.00` green PCB identifies its onboard ID chip as `ADP_EMMC_BGA153`. If `AUTO-EMMC_1B_1.8V @ISP` reports `Adapter not matched, use: ADP_EMMC_ISP / Current adapter: ADP_EMMC_BGA153`, select **`AUTO-EMMC_1B_1.8V @BGA153`** — it drives the side ISP adapter natively at **`2.4 MB/s`**.

### 4.2 Step 1 — Dump a Complete Verified Backup (`READ`)
In the **`Options`** tab:
* Uncheck `Read all and Save to ONE_KEY_GHOST project` and uncheck `Abandon last blank data of blocks, when read`.
* Set `MAX Speed Select` = **`20 MHZ`**.
* Set `Set VCCQ voltage` = `VCC=3.0V VCCQ=1.8V` and `Fine adjust voltage` = **`VCC - 0.2V`** (`2.8V`) / `VCCQ + 0.0V` (`1.8V`).
* Check `BOOT 1`, `BOOT 2`, `User Area` (`Single File Mode -> Read ALL`), and `Extented CSD (ECSD)`.
* Click **`READ`** to save `BOOT1.BIN`, `BOOT2.BIN`, `ECSD_CSD.BIN`, and `UserData.BIN`.

### 4.3 Step 2 — Build 64KB-Aligned Flash Chunks
Because `Xgpro`'s `Multiple Partition` mode enforces **`64 KB` (`0x10000`)** address alignment while Mobis partitions sit at `+0x4000` offsets, use [`patch_mes_system.py`](../patch_mes_system.py) and [`igas_emmc_isp_tool.py`](../igas_emmc_isp_tool.py) to build two exact `64 KB`-aligned chunks from your backup `UserData.BIN` (preserving `p1` tail, all `EBR` tables, and `p7` splash logo):

```bash
# 1. Patch MES system.ext4 to disable QuickBoot (ro.QB.enable=0)
python patch_mes_system.py system.ext4 -o 07_system_MES_NO_QB.ext4

# 2. Generate clean Android 4.2.2-compatible ext4 images (Linux / WSL)
UUID="57f8f4bc-abf4-655f-bf67-946fc0f9f25b"
FEATS="^64bit,^metadata_csum,^flex_bg,^huge_file,^dir_nlink,^extra_isize,^uninit_bg,^ext_attr,^dir_index,has_journal,resize_inode,filetype,extent,sparse_super,large_file"

truncate -s 469762048 p3_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/data"    -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p3_clean.ext4
truncate -s 117440512 p5_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/cache"   -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p5_clean.ext4
truncate -s  67108864 p11_clean.ext4 && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/qb_data" -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p11_clean.ext4

# 3. Assemble the two 64KB-aligned Xgpro files
python igas_emmc_isp_tool.py build-xgpro \
    --userdata UserData.BIN \
    --system 07_system_MES_NO_QB.ext4 \
    --recovery recovery.img \
    --clean-data p3_clean.ext4 \
    --clean-cache p5_clean.ext4 \
    --clean-qbdata p11_clean.ext4 \
    --out-dir ./XGPRO_READY_TO_FLASH
```
*(Note: If `p1 (boot)` on your bricked board is still Korean rather than `MES boot.img`, also flash `MES boot.img` to `p1` or prepend `0x00000000 .. 0x000FFFFF` from a dump containing `MES boot.img` at `0x4000`).*

### 4.4 Step 3 — Program in `Xgpro` (`PROG.`)
In the **`Options`** tab:
1. **Section 1 (`Operation Options`):** Check `Verify After Programming` and **`Skip of blank data when programming`**.
2. **Section 2 (`Reading / Erasing / Programming Options`):** **UNCHECK `BOOT 1`, `BOOT 2`, `ECSD`, and `CSD`** — leave **ONLY `User Area`** checked!
3. **Section 3 (`Erase / Blank Check`):** **UNCHECK `Erase Before Programming`** *(critical — leaving this checked on `ALL` wipes the MBR and the entire eMMC!)*.
4. **Section 4 (`Multiple Partition`):** Choose **`Multiple Partition (Address aligned by 64K)`** and check **only `<1>` and `<2>`**:

| Slot | Start Address | End Address | File Name | Size |
| :---: | :---: | :---: | :--- | :---: |
| ✅ `<1>` | `00 0100 0000` | `00 40A1 FFFF` | `PART1_SYS_DATA_REC_MISC.BIN` | `1,042,560 KB` |
| ✅ `<2>` | `00 4D02 0000` | `00 5101 FFFF` | `PART2_QBDATA_CLEAN.BIN` | `65,536 KB` |

Click **`PROG.`** (~6 minutes total including verification), unplug USB first, gently desolder all 6 wires, clean flux residue with IPA, reassemble, and insert your Middle East maps SD card!
