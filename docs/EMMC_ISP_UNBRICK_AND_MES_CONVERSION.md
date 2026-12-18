# KOR → MES Region Conversion & 1-Bit eMMC ISP Unbrick Guide
## Hyundai Mobis Standard Gen5 Navigation (`iGAS` / `Telechips TCC8931`)

This document details the complete hardware-verified procedure for converting Korean-market (`KOR`) Hyundai Grandeur IG (2017–2019) Standard Gen5 head units to Middle East (`MES` — Arabic/English UI, GCC radio stepping, and Middle East navigation maps), as well as recovering units stuck in the 3-minute **QuickBoot loop** via **1-Bit eMMC ISP** using an **XGecu T48**.

---

## 1. Hardware & Firmware Architecture

* **Target Unit:** Hyundai Mobis Gen5 Standard (`iGAS`), Regulatory Model `ATF10G8DG`
* **Mainboard PCB:** `D_AUDIO+ MAIN_DUAL` (`P/N: M3042001513` / `M3042001252F`)
* **SoC & OS:** `Telechips TCC8931` (Dual-Core ARM Cortex-A9), Android `4.2.2`
* **Tested Target Firmware:** `IG.MES.SOP.V142.250616.STD_H` + Maps `MES.18.50.53.021.301.0`

### Why Unmodified `KOR → MES` Cross-Flashing Causes a 3-Minute Bootloop
1. **QuickBoot Handshake Mismatch (`ro.QB.enable=1`):**
   Stock `KOR` firmware runs with `ro.QB.enable=0`, whereas stock `MES V142` ships with `ro.QB.enable=1`. When `MES` userland boots under the stock Korean bootloader (`mmcblk0boot0` / `lk.rom`), it attempts to generate a QuickBoot hibernate image (`Preparing Quick Boot Image -> Making Quickboot Image -> [extract_qb_data] Phase(1/3) -> Reboot`), resulting in an endless ~3-minute reboot cycle.
2. **Persistent Recovery BCB Flag in `p8 (misc)`:**
   Once QuickBoot generation triggers, it writes `boot-recovery --extract_qb_data_only --locale=en_US` into partition `p8 (misc)` at `0x40814000`. Even if `system` is later replaced, this BCB flag forces the bootloader back into recovery until `p8 (misc)` is zeroed out.
3. **Why Stock `BOOT1` (`lk.rom`) Must Be Left Untouched:**
   Raw `mmcblk0boot0` (`BOOT1.BIN`) does **not** begin with `lk.rom` at `0x0`:
   * `0x000000 .. 0x0001FF`: Telechips Boot Header (`target=0x82000000`, `init_len=0x9B8`, `lk_len=0x6C4DC`)
   * `0x000200 .. 0x000BB7`: Board-specific DRAM & clock initialization stage (`2,488 bytes`)
   * `0x000C00 .. 0x06D0DB`: Stock Korean `lk.rom` (`443,612 bytes`, SHA-256: `399ad4150d12bf6323ae59579ea2a3c1a3518ab4042f7aab96506979d80b635e`)
   Writing a standalone `MES lk.rom` (`452,116 bytes`) directly to `BOOT1` overwrites the header/DRAM stage and causes an immediate hard brick. Keeping stock `KOR BOOT1` untouched while setting `ro.QB.enable=0` in `MES system.ext4` yields a 100% stable cold boot with **zero hard-brick risk**.

---

## 2. Exact eMMC Partition Layout (MBR + Extended EBR)

The 8 GB eMMC (`7,818,182,656 bytes` User Area) uses a classic **MBR + Extended EBR** chain (no GPT). Note that most partitions sit at a `+0x4000` (`16 KB`) offset relative to `64 KB` boundaries:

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

## 3. Method A: Software-Only Conversion on a Working KOR Unit (No Disassembly)

If the Korean head unit is currently operational (not bootlooping), conversion can be performed strictly over **ADB** without opening the dashboard:

1. **Patch `MES system.ext4` Before Flashing:**
   Mount `system.ext4` on Linux/WSL, edit `/build.prop` to change `ro.QB.enable=1` to **`ro.QB.enable=0`**, and unmount cleanly.
2. **Enable ADB & Escalate to Root:**
   * Enter Engineering Mode and enable **ADB USB** or **Wi-Fi ADB**.
   * Connect via `adb shell` and execute `/system/bin/amossu` (factory setuid-root binary on KOR firmware; verify `uid=0(root)` with `id`).
3. **Full Partition Backup to SD Card (Mandatory):**
   ```sh
   mkdir -p /mnt/sdcard/backup_kor
   dd if=/dev/block/mmcblk0boot0 of=/mnt/sdcard/backup_kor/boot0.bin bs=1M
   dd if=/dev/block/platform/bdm/by-num/p1 of=/mnt/sdcard/backup_kor/p1_boot.img bs=4M
   dd if=/dev/block/platform/bdm/by-num/p2 of=/mnt/sdcard/backup_kor/p2_system.ext4 bs=4M
   dd if=/dev/block/platform/bdm/by-num/p6 of=/mnt/sdcard/backup_kor/p6_recovery.img bs=4M
   dd if=/dev/block/platform/bdm/by-num/p8 of=/mnt/sdcard/backup_kor/p8_misc.bin bs=1M
   sync
   ```
4. **Flash Patched MES Images & Clear `misc`:**
   *(Never touch `mmcblk0boot0`!)*
   ```sh
   dd if=/mnt/sdcard/07_system_MES_NO_QB.ext4 of=/dev/block/platform/bdm/by-num/p2 bs=4M
   dd if=/mnt/sdcard/02_boot_MES_MIDDLE_EAST.img of=/dev/block/platform/bdm/by-num/p1 bs=4M
   dd if=/mnt/sdcard/04_recovery_MES.img of=/dev/block/platform/bdm/by-num/p6 bs=4M
   dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p8 bs=64k count=1
   sync
   reboot recovery
   ```
5. **Factory Reset & Maps SD Card:**
   Perform **Wipe data / factory reset** from recovery (or flash clean Android 4.2.2 `ext4` images to `p3`, `p5`, `p11`), insert the Middle East map SD card, and reboot.

---

## 4. Method B: Hardware Unbrick via 1-Bit eMMC ISP (`XGecu T48`)

If the unit is already trapped in the QuickBoot bootloop with ADB inaccessible, recover it directly on the PCB using an **XGecu T48 (`TL866-3G`)** + **`XGecu EMMC_ISP (VER 2.00)`** green adapter.

### 4.1 Verified ISP Pinout (`D_AUDIO+ MAIN_DUAL` — `M3042001513`)

![Verified eMMC ISP Pinout](images/D_AUDIO_PLUS_MAIN_DUAL_ISP_PINOUT.png)

| Signal | Adapter Ribbon (`VER 2.00` Right-to-Left) | Verified PCB Solder Point |
| :---: | :---: | :--- |
| **`VCC (2.8V)`** | Pin `1` (`VCC`) | Top pad of black ferrite **`F300`** (between `C947` & `R339`) |
| **`VCCQ (1.8V)`** | Pin `2` (`VCCQ`) | Exposed round **gold via** directly above `R310`/`R313` (below `'I'` in `MAIN`) |
| **`GND`** | Pins `3` & `5` (`Gnd`) | 5-via silver ground pad near `C205`/`CN1100` *(keep `Gnd-CLK-Gnd` ribbon unsplit)* |
| **`CLK`** | Pin `4` (`CLK`) | Standalone exposed round **gold via** above `C325` (between `R300` & `C303`) |
| **`CMD`** | Pin `6` (`CMD`) | Exposed round **gold via (`★`)** above `C314` (`0 Ω` continuity to `R310` bottom pad) |
| **`DAT0 (D0)`** | Pin `10` (`D0`) | Right-side pad of the **middle horizontal resistor** (2nd of 3) left of crystal `X300` |
| `D3, D2, D1` | Pins `7, 8, 9` | **Do not connect** — trim or insulate exposed wire tips! |

> [!CAUTION]
> **Power Isolation Rule:** Disconnect the vehicle/bench **12V power harness completely**! Power the eMMC exclusively from the programmer (`VCC = 2.8V`, `VCCQ = 1.8V`). Keep ribbon length between **8–10 cm**.

### 4.2 `Xgpro v13.16` Configuration & `VER 2.00` Adapter Quirk
* **IC Selection Quirk:** The 2024 `EMMC_ISP VER: 2.00` green adapter identifies its onboard ID chip as `ADP_EMMC_BGA153`. Selecting `@ISP` triggers `Adapter not matched, use: ADP_EMMC_ISP`. Instead, select **`AUTO-EMMC_1B_1.8V @BGA153`**, which works seamlessly at **`2.4 MB/s`**.
* **Voltage & Clock (`Options` tab):**
  * `MAX Speed Select`: **`20 MHZ`**
  * `Set VCCQ voltage`: `VCC=3.0V VCCQ=1.8V` with `Fine adjust voltage`: **`VCC - 0.2V`** (= **`2.8V`**) and `VCCQ + 0.0V` (= **`1.8V`**).
* **Step 1 — Full Dump (`READ`):**
  * Uncheck `Read all and Save to ONE_KEY_GHOST project` and uncheck `Abandon last blank data of blocks, when read`.
  * Check `BOOT 1`, `BOOT 2`, `User Area`, and `Extented CSD (ECSD)`, then read and verify the complete dump.

### 4.3 Building & Flashing 64KB-Aligned Chunks (`PROG.`)
Because `Xgpro`'s `Multiple Partition` mode enforces **`64 KB` (`0x10000`)** address alignment while Mobis partitions sit at `+0x4000` offsets, raw partition images cannot be loaded directly at `0x01004000` without shifting partitions or corrupting `EBR` tables.

1. Generate clean Android `4.2.2`-compatible `ext4` images (`4096` block size, `256` inode size, legacy feature set without `64bit`/`metadata_csum`/`dir_index`/`ext_attr`):
   ```bash
   UUID="57f8f4bc-abf4-655f-bf67-946fc0f9f25b"
   FEATS="^64bit,^metadata_csum,^flex_bg,^huge_file,^dir_nlink,^extra_isize,^uninit_bg,^ext_attr,^dir_index,has_journal,resize_inode,filetype,extent,sparse_super,large_file"

   truncate -s 469762048 p3_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/data"    -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p3_clean.ext4
   truncate -s 117440512 p5_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/cache"   -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p5_clean.ext4
   truncate -s  67108864 p11_clean.ext4 && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/qb_data" -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p11_clean.ext4
   ```
2. Assemble the two 64KB-aligned chunks from your backup `UserData.BIN` using [`igas_emmc_isp_tool.py`](../igas_emmc_isp_tool.py):
   ```bash
   python igas_emmc_isp_tool.py build-xgpro \
       --userdata UserData.BIN \
       --system 07_system_MES_NO_QB.ext4 \
       --recovery 04_recovery_MES.img \
       --clean-data p3_clean.ext4 \
       --clean-cache p5_clean.ext4 \
       --clean-qbdata p11_clean.ext4 \
       --out-dir ./XGPRO_READY_TO_FLASH
   ```
3. Flash in `Xgpro` (`Options` tab):
   * **Section 1:** Check `Verify After Programming` and **`Skip of blank data when programming`**.
   * **Section 2:** **UNCHECK `BOOT 1`, `BOOT 2`, `ECSD`, and `CSD`** — leave **ONLY `User Area`** checked!
   * **Section 3:** **UNCHECK `Erase Before Programming`** (critical — leaving this checked on `ALL` wipes the MBR and entire chip!).
   * **Section 4:** Select **`Multiple Partition (Address aligned by 64K)`** and enable only `<1>` and `<2>`:
     * `<1>`: Start `00 0100 0000` | End `00 40A1 FFFF` | File `PART1_SYS_DATA_REC_MISC.BIN` (`1,042,560 KB`)
     * `<2>`: Start `00 4D02 0000` | End `00 5101 FFFF` | File `PART2_QBDATA_CLEAN.BIN` (`65,536 KB`)
   * Click **`PROG.`** (~6 minutes total including verification), disconnect USB, desolder the 6 wires, clean flux with IPA, reassemble, and insert the Middle East map SD card.
