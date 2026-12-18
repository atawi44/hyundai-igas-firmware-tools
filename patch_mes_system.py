#!/usr/bin/env python3
"""
Hyundai Mobis Gen5 (iGAS) Middle East System Patcher (No-QuickBoot)
===================================================================
Patches an extracted Middle East `system.ext4` image (`IG.MES.SOP.V142...`)
in-place (into a new output copy) by changing `ro.QB.enable=1` to
`ro.QB.enable=0` inside `/system/build.prop`.

Why this patch is required:
  Korean (`KOR`) Standard Gen5 units keep their factory `mmcblk0boot0` (`lk.rom`),
  which expects `ro.QB.enable=0`. Flashing an unmodified `MES` `system.ext4`
  (`ro.QB.enable=1`) causes an endless 3-minute QuickBoot reboot loop.
  Because `'1'` -> `'0'` is an exact 1-byte ASCII replacement inside an
  uncompressed ext4 data block (and Android 4.2.2 ext4 images do not use
  data-block checksums), replacing `ro.QB.enable=1` with `ro.QB.enable=0`
  works on Windows/macOS/Linux without needing root or a Linux loop mount!

Usage:
    python patch_mes_system.py system.ext4 -o 07_system_MES_NO_QB.ext4
"""

import argparse
import hashlib
import struct
import sys
from pathlib import Path


TARGET_BYTES = b"\nro.QB.enable=1\n"
PATCHED_BYTES = b"\nro.QB.enable=0\n"
EXPECTED_SYSTEM_SIZE = 452_984_832  # 432 MiB


def verify_ext4_superblock(buf: bytes) -> None:
    if len(buf) < 0x800:
        sys.exit("[!] Image is too small to be a valid ext4 partition.")
    magic = struct.unpack_from("<H", buf, 0x400 + 0x38)[0]
    if magic != 0xEF53:
        sys.exit(f"[!] Invalid ext4 superblock magic: 0x{magic:04X} (expected 0xEF53).")


def patch_system_image(inp: Path, out: Path) -> None:
    if not inp.is_file():
        sys.exit(f"[!] Input file not found: {inp}")

    print(f"[*] Reading {inp} ({inp.stat().st_size:,} bytes) ...")
    data = bytearray(inp.read_bytes())
    verify_ext4_superblock(data)

    if len(data) != EXPECTED_SYSTEM_SIZE:
        print(f"[!] Warning: image size is {len(data):,} B (standard iGAS p2 is {EXPECTED_SYSTEM_SIZE:,} B).")

    hits = []
    pos = 0
    while True:
        idx = data.find(TARGET_BYTES, pos)
        if idx == -1:
            break
        hits.append(idx)
        pos = idx + len(TARGET_BYTES)

    already_patched = data.count(PATCHED_BYTES)

    if not hits and already_patched > 0:
        print(f"[+] Image already has 'ro.QB.enable=0' ({already_patched} occurrence(s)) and zero active 'ro.QB.enable=1'.")
        if inp.resolve() != out.resolve():
            out.write_bytes(data)
            print(f"[+] Copied verified image -> {out}")
        return

    if not hits:
        sys.exit("[!] Could not find '\\nro.QB.enable=1\\n' inside the image. Is this a valid MES system.ext4?")

    for idx in hits:
        data[idx : idx + len(TARGET_BYTES)] = PATCHED_BYTES
        print(f"[+] Patched 'ro.QB.enable=1' -> 'ro.QB.enable=0' at byte offset 0x{idx + 1:08X}")

    assert data.count(TARGET_BYTES) == 0, "Failed to patch all occurrences!"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)

    sha256 = hashlib.sha256(data).hexdigest()
    print(f"[+] Saved patched No-QuickBoot system image -> {out}")
    print(f"    Size   : {len(data):,} bytes")
    print(f"    SHA256 : {sha256}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Patch MES system.ext4 to disable QuickBoot (ro.QB.enable=0)")
    parser.add_argument("input", help="Path to extracted MES system.ext4")
    parser.add_argument(
        "-o",
        "--output",
        default="07_system_MES_NO_QB.ext4",
        help="Output path for patched system image (default: 07_system_MES_NO_QB.ext4)",
    )
    args = parser.parse_args()
    patch_system_image(Path(args.input), Path(args.output))


if __name__ == "__main__":
    main()
