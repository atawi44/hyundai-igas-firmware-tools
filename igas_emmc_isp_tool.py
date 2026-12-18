#!/usr/bin/env python3
"""
Hyundai Mobis Gen5 (iGAS) eMMC Dump Analyzer & Xgpro ISP Tool
=============================================================
Utilities for inspecting raw eMMC dumps (BOOT1 / UserData.BIN), extracting
the unencrypted Telechips Little Kernel bootloader (lk.rom), parsing the
MBR + Extended EBR partition chain, and building 64KB-aligned flash chunks
for XGecu T48 (Xgpro Multiple Partition mode) while preserving EBR tables.

Usage examples:
  1) Inspect MBR/EBR partition table & misc BCB status from a UserData.BIN dump:
     python igas_emmc_isp_tool.py inspect-userdata UserData.BIN

  2) Inspect BOOT1.BIN (mmcblk0boot0) header and extract pure lk.rom:
     python igas_emmc_isp_tool.py extract-lk BOOT1.BIN -o lk.rom

  3) Build 64KB-aligned Xgpro flash chunks (Part 1 & Part 2) from a backup dump:
     python igas_emmc_isp_tool.py build-xgpro \
         --userdata UserData.BIN \
         --system 07_system_MES_NO_QB.ext4 \
         --recovery 04_recovery_MES.img \
         --clean-data p3_clean.ext4 \
         --clean-cache p5_clean.ext4 \
         --clean-qbdata p11_clean.ext4 \
         --out-dir ./XGPRO_READY_TO_FLASH
"""

import argparse
import hashlib
import struct
import sys
from pathlib import Path


KNOWN_PARTITIONS = {
    1:  ("boot",     "Raw Android Boot Image"),
    2:  ("system",   "Android /system (ext4)"),
    3:  ("data",     "Userdata /data (ext4)"),
    5:  ("cache",    "Recovery /cache (ext4)"),
    6:  ("recovery", "Raw Android Recovery Image"),
    7:  ("splash",   "Boot Logo BMP"),
    8:  ("misc",     "Bootloader Control Block (BCB)"),
    9:  ("tcc/klog", "Telechips Kernel Log"),
    10: ("snapshot", "QuickBoot Hibernate Snapshot"),
    11: ("qb_data",  "QuickBoot Data /qb_data (ext4)"),
    12: ("upgrade",  "OTA Staging /storage/upgrade (ext4)"),
    13: ("mymusic",  "MyMusic Storage (ext4)"),
    14: ("vr",       "Voice Recognition /storage/vr (ext4)"),
    15: ("log",      "System Dropbox Logs (ext4)"),
}


def parse_mbr_ebr(f) -> list:
    """Parse primary MBR + Extended EBR chain from an open binary file."""
    f.seek(0)
    mbr = f.read(512)
    if len(mbr) < 512 or mbr[510:512] != b"\x55\xaa":
        raise ValueError("Invalid MBR signature (expected 0x55AA at offset 510).")

    parts = []
    for i in range(4):
        entry = mbr[446 + i * 16 : 446 + (i + 1) * 16]
        _, ptype, lba_start, lba_count = struct.unpack("<B3xB3xII", entry)
        if lba_count == 0:
            continue
        if ptype not in (0x05, 0x0F, 0x85):
            parts.append((i + 1, ptype, lba_start, lba_count, None))
        else:
            ext_base = lba_start
            cur_ebr = ext_base
            log_idx = 5
            while True:
                f.seek(cur_ebr * 512)
                ebr = f.read(512)
                if len(ebr) < 512 or ebr[510:512] != b"\x55\xaa":
                    raise ValueError(f"Invalid EBR signature at LBA {cur_ebr} (0x{cur_ebr * 512:X}).")
                _, pt1, rel_start1, cnt1 = struct.unpack("<B3xB3xII", ebr[446:462])
                _, pt2, rel_start2, cnt2 = struct.unpack("<B3xB3xII", ebr[462:478])
                if cnt1 > 0:
                    parts.append((log_idx, pt1, cur_ebr + rel_start1, cnt1, cur_ebr))
                    log_idx += 1
                if pt2 in (0x05, 0x0F, 0x85) and cnt2 > 0:
                    cur_ebr = ext_base + rel_start2
                else:
                    break
    return parts


def cmd_inspect_userdata(args) -> None:
    path = Path(args.userdata)
    if not path.is_file():
        sys.exit(f"[!] File not found: {path}")

    with open(path, "rb") as f:
        parts = parse_mbr_ebr(f)
        print(f"[+] Parsed {len(parts)} partitions from {path.name} ({path.stat().st_size:,} bytes):\n")
        print(f"{'Part':<5} {'Name':<10} {'Start Hex':<13} {'End Hex':<13} {'Size (MB)':>9}  {'64K Offset':<10} {'EBR Hex'}")
        print("-" * 82)
        p8_offset = None
        for pnum, ptype, start_lba, cnt_lba, ebr_lba in parts:
            start_b = start_lba * 512
            end_b = (start_lba + cnt_lba) * 512 - 1
            size_mb = (cnt_lba * 512) / (1024 * 1024)
            rem64 = f"+0x{start_b % 65536:04X}"
            name = KNOWN_PARTITIONS.get(pnum, (f"type_{ptype:02x}", ""))[0]
            ebr_str = f"0x{ebr_lba * 512:09X}" if ebr_lba is not None else "-"
            print(f"p{pnum:<4d} {name:<10} 0x{start_b:09X}   0x{end_b:09X}   {size_mb:9.2f}  {rem64:<10} {ebr_str}")
            if pnum == 8:
                p8_offset = start_b

        if p8_offset is not None:
            f.seek(p8_offset)
            bcb = f.read(128)
            bcb_printable = bcb.replace(b"\x00", b" ").strip().decode("ascii", errors="replace")
            print("\n[+] Partition p8 (misc) BCB check:")
            if any(bcb):
                print(f"    WARNING - Non-zero BCB command found: {bcb_printable!r}")
                print("    (If '--extract_qb_data_only' is present, it will force an endless QuickBoot recovery loop!)")
            else:
                print("    CLEAN (all zeros — no stuck recovery command).")


def cmd_extract_lk(args) -> None:
    path = Path(args.boot1)
    if not path.is_file():
        sys.exit(f"[!] File not found: {path}")

    data = path.read_bytes()
    if len(data) < 0x1000:
        sys.exit("[!] BOOT1 file is too small.")

    target_addr, init_addr, init_len, lk_len = struct.unpack("<IIII", data[:16])
    print(f"[+] Telechips BOOT1 Header ({path.name}):")
    print(f"    Target Load Address : 0x{target_addr:08X}")
    print(f"    DRAM Init Stage     : 0x000200 .. 0x{0x200 + init_len - 1:06X} ({init_len:,} bytes)")
    print(f"    lk.rom Payload      : 0x000C00 .. 0x{0xC00 + lk_len - 1:06X} ({lk_len:,} bytes)")

    if 0xC00 + lk_len > len(data):
        sys.exit(f"[!] Invalid lk.rom length 0x{lk_len:X} exceeds file size.")

    lk_bytes = data[0xC00 : 0xC00 + lk_len]
    digest = hashlib.sha256(lk_bytes).hexdigest()
    print(f"    lk.rom SHA-256      : {digest}")

    if args.output:
        out = Path(args.output)
        out.write_bytes(lk_bytes)
        print(f"[+] Extracted lk.rom ({len(lk_bytes):,} bytes) -> {out}")


def cmd_build_xgpro(args) -> None:
    """
    Build two 64KB-aligned chunks for Xgpro Multiple Partition programming:
      - PART1_SYS_DATA_REC_MISC.BIN : 0x001000000 .. 0x040A1FFFF (1,067,581,440 B)
      - PART2_QBDATA_CLEAN.BIN      : 0x04D020000 .. 0x05101FFFF (   67,108,864 B)
    """
    userdata_path = Path(args.userdata)
    sys_bytes = Path(args.system).read_bytes()
    rec_bytes = Path(args.recovery).read_bytes()
    p3_clean = Path(args.clean_data).read_bytes()
    p5_clean = Path(args.clean_cache).read_bytes()
    p11_clean = Path(args.clean_qbdata).read_bytes()

    if len(sys_bytes) != 452984832:
        sys.exit(f"[!] Expected system image size 452,984,832 B, got {len(sys_bytes):,} B.")
    if len(rec_bytes) > 16777216:
        sys.exit(f"[!] Recovery image exceeds 16 MB ({len(rec_bytes):,} B).")
    if len(p3_clean) != 469762048:
        sys.exit(f"[!] Expected p3 clean ext4 size 469,762,048 B, got {len(p3_clean):,} B.")
    if len(p5_clean) != 117440512:
        sys.exit(f"[!] Expected p5 clean ext4 size 117,440,512 B, got {len(p5_clean):,} B.")
    if len(p11_clean) != 67108864:
        sys.exit(f"[!] Expected p11 clean ext4 size 67,108,864 B, got {len(p11_clean):,} B.")

    # Verify ro.QB.enable=0 is present inside system image
    # (Note: loop-mounted ext4 edits may leave an unallocated old block containing ro.QB.enable=1,
    # whereas unpatched stock MES images have zero occurrences of ro.QB.enable=0).
    if b"\nro.QB.enable=0\n" not in sys_bytes:
        sys.exit(
            "[!] SAFETY ABORT: system image does not contain 'ro.QB.enable=0'!\n"
            "    Run: python patch_mes_system.py system.ext4 -o 07_system_MES_NO_QB.ext4 first."
        )

    rec_padded = rec_bytes + b"\x00" * (16777216 - len(rec_bytes))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(userdata_path, "rb") as f:
        f.seek(0x001000000)
        tail_p1 = f.read(0x4000)

        f.seek(0x038004000)
        ebr_p5 = f.read(0x4000)
        if ebr_p5[510:512] != b"\x55\xaa":
            sys.exit("[!] Missing EBR signature at 0x038004000 (p5).")

        f.seek(0x03F008000)
        ebr_p6 = f.read(0x4000)
        if ebr_p6[510:512] != b"\x55\xaa":
            sys.exit("[!] Missing EBR signature at 0x03F008000 (p6).")

        f.seek(0x04000C000)
        ebr_p7_to_ebr_p8 = f.read(0x4000 + 8388608 + 0x4000)
        if ebr_p7_to_ebr_p8[510:512] != b"\x55\xaa" or ebr_p7_to_ebr_p8[-0x4000 + 510 : -0x4000 + 512] != b"\x55\xaa":
            sys.exit("[!] Missing EBR signature around p7/p8.")

    p8_cleared_head = b"\x00" * (0x040A20000 - 0x040814000)

    part1 = out_dir / "PART1_SYS_DATA_REC_MISC.BIN"
    with open(part1, "wb") as out1:
        out1.write(tail_p1)
        out1.write(sys_bytes)
        out1.write(p3_clean)
        out1.write(ebr_p5)
        out1.write(p5_clean)
        out1.write(ebr_p6)
        out1.write(rec_padded)
        out1.write(ebr_p7_to_ebr_p8)
        out1.write(p8_cleared_head)

    part2 = out_dir / "PART2_QBDATA_CLEAN.BIN"
    part2.write_bytes(p11_clean)

    print(f"[+] Built 64KB-aligned Xgpro chunks in: {out_dir}")
    print(f"    <1> 00 0100 0000 .. 00 40A1 FFFF : {part1.name} ({part1.stat().st_size:,} B)")
    print(f"    <2> 00 4D02 0000 .. 00 5101 FFFF : {part2.name} ({part2.stat().st_size:,} B)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hyundai Mobis Gen5 (iGAS) eMMC ISP & Partition Tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect-userdata", help="Parse MBR/EBR partition layout and check p8 (misc) BCB")
    p_ins.add_argument("userdata", help="Path to raw UserData.BIN dump")
    p_ins.set_defaults(func=cmd_inspect_userdata)

    p_lk = sub.add_parser("extract-lk", help="Inspect Telechips BOOT1.BIN header and extract lk.rom")
    p_lk.add_argument("boot1", help="Path to raw BOOT1.BIN (mmcblk0boot0) dump")
    p_lk.add_argument("-o", "--output", help="Output path for extracted lk.rom")
    p_lk.set_defaults(func=cmd_extract_lk)

    p_xg = sub.add_parser("build-xgpro", help="Assemble 64KB-aligned flash chunks for XGecu Xgpro")
    p_xg.add_argument("--userdata", required=True, help="Original UserData.BIN dump (preserves p1 tail, EBRs, splash)")
    p_xg.add_argument("--system", required=True, help="Patched MES system.ext4 (ro.QB.enable=0)")
    p_xg.add_argument("--recovery", required=True, help="MES recovery.img")
    p_xg.add_argument("--clean-data", required=True, help="Clean Android 4.2.2 ext4 image for p3 (448 MB)")
    p_xg.add_argument("--clean-cache", required=True, help="Clean Android 4.2.2 ext4 image for p5 (112 MB)")
    p_xg.add_argument("--clean-qbdata", required=True, help="Clean Android 4.2.2 ext4 image for p11 (64 MB)")
    p_xg.add_argument("--out-dir", required=True, help="Output directory")
    p_xg.set_defaults(func=cmd_build_xgpro)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
