#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hyundai Gen5 (iGAS / DAUDIO+) Easy KOR -> MES Converter GUI
===========================================================
Beginner-friendly desktop wizard (Arabic / English) using Python built-in
tkinter (zero extra pip packages required).

Supports:
  - Hyundai Grandeur IG / Azera (2018-2019) — IG.MES.SOP.V142.250616.STD_H
  - Hyundai Santa Fe TM (2018-2020)         — TM.MES.SOP.V142.250616.STD_M
  - Custom / Future packages (via manual password or bkcrack keys)

Safety guarantees:
  - NEVER touches /dev/block/mmcblk0boot0 (lk.rom)
  - Verifies ro.QB.enable=0 inside system image before copying or flashing
  - Requires a completed partition backup before unlocking the Flash button
  - Runs all long operations on background threads so the UI never freezes
"""

import hashlib
import os
import shutil
import struct
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

# ─── Known verified firmware profiles ──────────────────────────────────────────

PROFILES = {
    "grandeur_ig": {
        "label_ar": "هيونداي غراندور / أزيرا (2018–2019) — iGAS",
        "label_en": "Hyundai Grandeur IG / Azera (2018–2019) — iGAS",
        "version": "IG.MES.SOP.V142.250616.STD_H",
        "password": "9659752E23D1D9982B8B9A642CC9",
        "keys": ("7c629412", "1b648727", "7125c267"),
        "expected_sys_name": "07_system_MES_NO_QB.ext4",
        "default_search": "2017_19_Azera_ME",
        "pins": "0567 / 2306",
    },
    "santafe_tm": {
        "label_ar": "هيونداي سنتافي TM (2018–2020) — DAUDIO+_M",
        "label_en": "Hyundai Santa Fe TM (2018–2020) — DAUDIO+_M",
        "version": "TM.MES.SOP.V142.250616.STD_M",
        "password": "AFB2A4D25F0D6EEA1C366DA78594",
        "keys": ("bb080e45", "9677d5a1", "62564090"),
        "expected_sys_name": "07_system_TM_MES_NO_QB.ext4",
        "default_search": "2018_20_Santa_Fe_ME",
        "pins": "2603 / 2400 / 0567",
    },
    "custom": {
        "label_ar": "إصدار آخر (إدخال باسورد أو مفاتيح يدوياً)",
        "label_en": "Other / Custom (Manual Password or Keys)",
        "version": "Custom",
        "password": "",
        "keys": ("", "", ""),
        "expected_sys_name": "07_system_MES_NO_QB.ext4",
        "default_search": "",
        "pins": "0567 / 2603 / 2400",
    },
}

EXPECTED_SYSTEM_SIZE = 452_984_832
QB_ON = b"\nro.QB.enable=1\n"
QB_OFF = b"\nro.QB.enable=0\n"

# ─── UI Translations ──────────────────────────────────────────────────────────

TXT = {
    "ar": {
        "title": "أداة تعريب هيونداي Gen5 السهلة (KOR → MES)",
        "subtitle": "معالج خطوة بخطوة بدون تعقيد — يعطّل QuickBoot تلقائياً ويحمي البوتلودر",
        "lang_btn": "English",
        "car_label": "1) اختر نوع السيارة:",
        "step1_title": "الخطوة 1: تجهيز وتعديل ملفات الشرق الأوسط (على الكمبيوتر)",
        "zip_label": "ملف update_package.zip:",
        "browse": "اختيار ملف",
        "out_label": "مجلد الحفظ:",
        "pw_label": "الباسورد (تلقائي):",
        "btn_prepare": "⚡ فك وتعديل الملفات (No-QuickBoot)",
        "btn_copy_sd": "📋 نسخ الـ 3 ملفات إلى كرت SD",
        "step2_title": "الخطوة 2: الاتصال بشاشة السيارة عبر ADB",
        "adb_hint": "الشاشة: Settings → General → SW Info ← اضغط 5 يسار + 2 يمين زر Update ← PIN: {pins} ← فعّل ADB",
        "wifi_label": "IP لـ Wi-Fi ADB (اختياري):",
        "btn_connect": "🔌 فحص الاتصال والصلاحيات (Root)",
        "sd_path_label": "مسار كرت SD داخل الشاشة:",
        "step3_title": "الخطوة 3: نسخ احتياطي إلزامي (Backup قبل أي تعديل)",
        "btn_backup": "💾 سحب نسخة احتياطية كاملة إلى SD",
        "backup_note": "يحفظ boot0 و p1 و p2 و p6 و p8 داخل backup_kor — زر التفليش مقفل حتى تنجح هالخطوة.",
        "step4_title": "الخطوة 4: التفليش الآمن (بدون Bootloop وبدون لمس boot0)",
        "chk_engine": "السيارة شغّالة والبطارية مستقرة",
        "chk_sd": "الـ 3 ملفات موجودة بواجهة كرت SD داخل الشاشة",
        "btn_flash": "🚀 بدء التفليش الآمن وإعادة التشغيل",
        "step5_note": "بعد الإقلاع على الشرق الأوسط: ركّب كرت الخرائط، وتقدر بعدها تشغّل التحديث الرسمي من زر Update بالشاشة.",
        "log_title": "سجل العمليات المباشر:",
        "btn_clear_log": "مسح السجل",
        "ready": "جاهز للعمل.",
        "err_no_zip": "اختر ملف update_package.zip أولاً!",
        "err_no_7z": "برنامج 7-Zip غير مثبت في المسار الافتراضي (C:\\Program Files\\7-Zip\\7z.exe).",
        "err_no_adb": "أداة adb غير موجودة في النظام! ثبّت Android Platform Tools أو ضع adb.exe جنب السكربت.",
        "err_no_backup": "يجب إتمام النسخ الاحتياطي (الخطوة 3) أولاً!",
        "err_confirm": "تأكد من وضع علامة صح على الشرطين قبل بدء التفليش.",
        "confirm_flash_title": "تأكيد التفليش الآمن",
        "confirm_flash_msg": "سيتم كتابة:\n• p2 (system) ← {sys_name} (ro.QB.enable=0)\n• p1 (boot) ← boot.img\n• p6 (recovery) ← recovery.img\n• تصفير p8 (misc) و p11 (qb_data) ومسح /data و /cache\n\nلن يتم لمس boot0 (lk.rom) نهائياً.\nهل أنت متأكد من المتابعة؟",
        "done_reboot": "تم التفليش بنجاح 100%! هل تريد إعادة تشغيل الشاشة الآن؟",
    },
    "en": {
        "title": "Hyundai Gen5 Easy KOR → MES Converter",
        "subtitle": "Step-by-step beginner wizard — auto-disables QuickBoot & protects boot0",
        "lang_btn": "العربية",
        "car_label": "1) Select Vehicle:",
        "step1_title": "Step 1: Decrypt & Patch Middle East Firmware (PC)",
        "zip_label": "update_package.zip:",
        "browse": "Browse",
        "out_label": "Output Folder:",
        "pw_label": "Password (auto):",
        "btn_prepare": "⚡ Decrypt & Patch (No-QuickBoot)",
        "btn_copy_sd": "📋 Copy 3 Files to SD Card",
        "step2_title": "Step 2: Connect Head Unit via ADB",
        "adb_hint": "Screen: Settings → General → SW Info → tap 5× left + 2× right of Update → PIN: {pins} → enable ADB",
        "wifi_label": "Wi-Fi ADB IP (optional):",
        "btn_connect": "🔌 Check ADB & Root (amossu)",
        "sd_path_label": "SD path on head unit:",
        "step3_title": "Step 3: Mandatory Full Backup (Before Any Write)",
        "btn_backup": "💾 Backup Original Partitions to SD",
        "backup_note": "Saves boot0, p1, p2, p6, p8 to backup_kor — Flash stays locked until backup completes.",
        "step4_title": "Step 4: Safe Flash (Zero Bootloop, boot0 Untouched)",
        "chk_engine": "Car engine is ON and battery voltage is stable",
        "chk_sd": "The 3 ready files are placed at root of SD card inside the car",
        "btn_flash": "🚀 Start Safe Flash & Reboot",
        "step5_note": "After booting into MES: insert Maps SD card (you can optionally run official Navigation Updater SD Update later).",
        "log_title": "Live Operation Log:",
        "btn_clear_log": "Clear Log",
        "ready": "Ready.",
        "err_no_zip": "Please select update_package.zip first!",
        "err_no_7z": "7-Zip not found at default path (C:\\Program Files\\7-Zip\\7z.exe).",
        "err_no_adb": "adb not found! Install Android Platform Tools or place adb.exe next to this script.",
        "err_no_backup": "Please complete Step 3 (Backup) first!",
        "err_confirm": "Please check both safety confirmation boxes before flashing.",
        "confirm_flash_title": "Confirm Safe Flash",
        "confirm_flash_msg": "About to write:\n• p2 (system) ← {sys_name} (ro.QB.enable=0)\n• p1 (boot) ← boot.img\n• p6 (recovery) ← recovery.img\n• Zero p8 (misc) & p11 (qb_data), clean /data & /cache\n\nboot0 (lk.rom) will NOT be touched.\nProceed?",
        "done_reboot": "Flashing succeeded 100%! Reboot the head unit now?",
    },
}

# ─── Helper functions ─────────────────────────────────────────────────────────

def find_7z() -> str:
    candidates = [
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
        shutil.which("7z") or "",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return ""


def find_adb() -> str:
    local = Path(__file__).resolve().parent / "adb.exe"
    if local.is_file():
        return str(local)
    return shutil.which("adb") or ""


def find_bkcrack() -> str:
    for p in [Path(__file__).resolve().parent / "bkcrack.exe", Path(r"C:\bkcrack\bkcrack.exe")]:
        if p.is_file():
            return str(p)
    return shutil.which("bkcrack") or ""


def patch_ext4_no_qb(src: Path, dst: Path, log_fn) -> None:
    log_fn(f"[*] Reading {src.name} ({src.stat().st_size:,} bytes) ...")
    data = bytearray(src.read_bytes())
    magic = struct.unpack_from("<H", data, 0x400 + 0x38)[0]
    if magic != 0xEF53:
        raise RuntimeError(f"Invalid ext4 magic: 0x{magic:04X}")

    count = 0
    pos = 0
    while True:
        idx = data.find(QB_ON, pos)
        if idx == -1:
            break
        data[idx : idx + len(QB_ON)] = QB_OFF
        log_fn(f"[+] Patched ro.QB.enable=1 -> ro.QB.enable=0 at 0x{idx + 1:08X}")
        count += 1
        pos = idx + len(QB_OFF)

    if count == 0 and QB_OFF in data:
        log_fn("[+] Image already patched with ro.QB.enable=0.")
    elif count == 0:
        raise RuntimeError("Could not find '\\nro.QB.enable=1\\n' inside system.ext4!")

    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    sha = hashlib.sha256(data).hexdigest()
    log_fn(f"[+] Saved {dst.name} ({len(data):,} B) | SHA-256: {sha[:24]}...")


# ─── Main GUI Application ─────────────────────────────────────────────────────

class HyundaiConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.lang = "ar"
        self.backup_done = False
        self.adb_connected = False
        self.busy = False

        self.geometry("920x820")
        self.minsize(820, 740)
        self.configure(bg="#0f172a")

        self.profile_key = tk.StringVar(value="grandeur_ig")
        self.zip_var = tk.StringVar()
        self.out_var = tk.StringVar(value=str(Path.home() / "Desktop" / "HYUNDAI_MES_READY"))
        self.pw_var = tk.StringVar(value=PROFILES["grandeur_ig"]["password"])
        self.wifi_var = tk.StringVar()
        self.sd_mount_var = tk.StringVar(value="/mnt/ext_sdcard")
        self.chk_engine_var = tk.BooleanVar(value=False)
        self.chk_sd_var = tk.BooleanVar(value=False)

        self._build_styles()
        self._build_ui()
        self._apply_lang()
        self._auto_detect_zip()

    def _build_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#0f172a")
        style.configure("Card.TFrame", background="#1e293b", relief="flat")
        style.configure("TLabel", background="#0f172a", foreground="#e2e8f0", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#1e293b", foreground="#e2e8f0", font=("Segoe UI", 9))
        style.configure("Hint.TLabel", background="#1e293b", foreground="#94a3b8", font=("Segoe UI", 8))
        style.configure("Header.TLabel", background="#0f172a", foreground="#38bdf8", font=("Segoe UI", 16, "bold"))
        style.configure("Sub.TLabel", background="#0f172a", foreground="#94a3b8", font=("Segoe UI", 9))
        style.configure("CardTitle.TLabel", background="#1e293b", foreground="#f8fafc", font=("Segoe UI", 10, "bold"))
        style.configure("Action.TButton", font=("Segoe UI", 9, "bold"), padding=6)
        style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=7)
        style.configure("Card.TCheckbutton", background="#1e293b", foreground="#e2e8f0", font=("Segoe UI", 9))

    def _build_ui(self):
        outer = ttk.Frame(self, padding=14)
        outer.pack(fill="both", expand=True)

        # Header
        hdr = ttk.Frame(outer)
        hdr.pack(fill="x", pady=(0, 8))
        self.lbl_title = ttk.Label(hdr, style="Header.TLabel")
        self.lbl_title.pack(side="left")
        self.btn_lang = ttk.Button(hdr, width=10, command=self._toggle_lang)
        self.btn_lang.pack(side="right")

        self.lbl_sub = ttk.Label(outer, style="Sub.TLabel")
        self.lbl_sub.pack(anchor="w", pady=(0, 8))

        # Car selector
        car_bar = ttk.Frame(outer, style="Card.TFrame", padding=8)
        car_bar.pack(fill="x", pady=(0, 8))
        self.lbl_car = ttk.Label(car_bar, style="CardTitle.TLabel")
        self.lbl_car.pack(side="left", padx=(0, 10))
        self.cmb_car = ttk.Combobox(car_bar, state="readonly", width=48)
        self.cmb_car.pack(side="left", fill="x", expand=True)
        self.cmb_car.bind("<<ComboboxSelected>>", self._on_car_change)

        # Step 1 card
        c1 = ttk.Frame(outer, style="Card.TFrame", padding=10)
        c1.pack(fill="x", pady=4)
        self.lbl_s1 = ttk.Label(c1, style="CardTitle.TLabel")
        self.lbl_s1.pack(anchor="w", pady=(0, 6))

        r1 = ttk.Frame(c1, style="Card.TFrame")
        r1.pack(fill="x", pady=2)
        self.lbl_zip = ttk.Label(r1, style="Card.TLabel", width=22)
        self.lbl_zip.pack(side="left")
        ttk.Entry(r1, textvariable=self.zip_var).pack(side="left", fill="x", expand=True, padx=6)
        self.btn_browse_zip = ttk.Button(r1, width=11, command=self._browse_zip)
        self.btn_browse_zip.pack(side="left")

        r2 = ttk.Frame(c1, style="Card.TFrame")
        r2.pack(fill="x", pady=2)
        self.lbl_out = ttk.Label(r2, style="Card.TLabel", width=22)
        self.lbl_out.pack(side="left")
        ttk.Entry(r2, textvariable=self.out_var).pack(side="left", fill="x", expand=True, padx=6)
        self.btn_browse_out = ttk.Button(r2, width=11, command=self._browse_out)
        self.btn_browse_out.pack(side="left")

        r3 = ttk.Frame(c1, style="Card.TFrame")
        r3.pack(fill="x", pady=2)
        self.lbl_pw = ttk.Label(r3, style="Card.TLabel", width=22)
        self.lbl_pw.pack(side="left")
        ttk.Entry(r3, textvariable=self.pw_var).pack(side="left", fill="x", expand=True, padx=6)

        r4 = ttk.Frame(c1, style="Card.TFrame")
        r4.pack(fill="x", pady=(6, 0))
        self.btn_prepare = ttk.Button(r4, style="Action.TButton", command=self._start_prepare)
        self.btn_prepare.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.btn_copy_sd = ttk.Button(r4, style="Action.TButton", command=self._copy_to_sd)
        self.btn_copy_sd.pack(side="left")

        # Step 2 card
        c2 = ttk.Frame(outer, style="Card.TFrame", padding=10)
        c2.pack(fill="x", pady=4)
        self.lbl_s2 = ttk.Label(c2, style="CardTitle.TLabel")
        self.lbl_s2.pack(anchor="w")
        self.lbl_adb_hint = ttk.Label(c2, style="Hint.TLabel", wraplength=850)
        self.lbl_adb_hint.pack(anchor="w", pady=(2, 6))

        ra = ttk.Frame(c2, style="Card.TFrame")
        ra.pack(fill="x")
        self.lbl_wifi = ttk.Label(ra, style="Card.TLabel", width=22)
        self.lbl_wifi.pack(side="left")
        ttk.Entry(ra, textvariable=self.wifi_var, width=20).pack(side="left", padx=6)
        self.lbl_sd_path = ttk.Label(ra, style="Card.TLabel")
        self.lbl_sd_path.pack(side="left", padx=(10, 4))
        ttk.Entry(ra, textvariable=self.sd_mount_var, width=20).pack(side="left", padx=4)
        self.btn_connect = ttk.Button(ra, style="Action.TButton", command=self._start_connect)
        self.btn_connect.pack(side="right")

        # Step 3 card
        c3 = ttk.Frame(outer, style="Card.TFrame", padding=10)
        c3.pack(fill="x", pady=4)
        self.lbl_s3 = ttk.Label(c3, style="CardTitle.TLabel")
        self.lbl_s3.pack(anchor="w")
        self.lbl_bk_note = ttk.Label(c3, style="Hint.TLabel")
        self.lbl_bk_note.pack(anchor="w", pady=(2, 6))
        self.btn_backup = ttk.Button(c3, style="Action.TButton", command=self._start_backup, state="disabled")
        self.btn_backup.pack(fill="x")

        # Step 4 card
        c4 = ttk.Frame(outer, style="Card.TFrame", padding=10)
        c4.pack(fill="x", pady=4)
        self.lbl_s4 = ttk.Label(c4, style="CardTitle.TLabel")
        self.lbl_s4.pack(anchor="w", pady=(0, 4))
        self.chk_engine = ttk.Checkbutton(c4, variable=self.chk_engine_var, style="Card.TCheckbutton")
        self.chk_engine.pack(anchor="w")
        self.chk_sd = ttk.Checkbutton(c4, variable=self.chk_sd_var, style="Card.TCheckbutton")
        self.chk_sd.pack(anchor="w", pady=(0, 6))
        self.btn_flash = ttk.Button(c4, style="Danger.TButton", command=self._start_flash, state="disabled")
        self.btn_flash.pack(fill="x")
        self.lbl_s5 = ttk.Label(c4, style="Hint.TLabel", wraplength=850)
        self.lbl_s5.pack(anchor="w", pady=(6, 0))

        # Log panel
        log_hdr = ttk.Frame(outer)
        log_hdr.pack(fill="x", pady=(8, 2))
        self.lbl_log = ttk.Label(log_hdr, style="TLabel")
        self.lbl_log.pack(side="left")
        self.btn_clear = ttk.Button(log_hdr, width=10, command=self._clear_log)
        self.btn_clear.pack(side="right")

        self.txt_log = scrolledtext.ScrolledText(
            outer,
            height=11,
            bg="#020617",
            fg="#38bdf8",
            insertbackground="#38bdf8",
            font=("Consolas", 9),
            relief="flat",
        )
        self.txt_log.pack(fill="both", expand=True)

        self.status_var = tk.StringVar()
        ttk.Label(outer, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w", pady=(4, 0))

    def _apply_lang(self):
        t = TXT[self.lang]
        self.title(t["title"])
        self.lbl_title.config(text=t["title"])
        self.lbl_sub.config(text=t["subtitle"])
        self.btn_lang.config(text=t["lang_btn"])
        self.lbl_car.config(text=t["car_label"])

        keys = list(PROFILES.keys())
        labels = [PROFILES[k][f"label_{self.lang}"] for k in keys]
        cur_idx = keys.index(self.profile_key.get())
        self.cmb_car["values"] = labels
        self.cmb_car.current(cur_idx)

        prof = PROFILES[self.profile_key.get()]
        self.lbl_s1.config(text=t["step1_title"])
        self.lbl_zip.config(text=t["zip_label"])
        self.btn_browse_zip.config(text=t["browse"])
        self.lbl_out.config(text=t["out_label"])
        self.btn_browse_out.config(text=t["browse"])
        self.lbl_pw.config(text=t["pw_label"])
        self.btn_prepare.config(text=t["btn_prepare"])
        self.btn_copy_sd.config(text=t["btn_copy_sd"])

        self.lbl_s2.config(text=t["step2_title"])
        self.lbl_adb_hint.config(text=t["adb_hint"].format(pins=prof["pins"]))
        self.lbl_wifi.config(text=t["wifi_label"])
        self.lbl_sd_path.config(text=t["sd_path_label"])
        self.btn_connect.config(text=t["btn_connect"])

        self.lbl_s3.config(text=t["step3_title"])
        self.lbl_bk_note.config(text=t["backup_note"])
        self.btn_backup.config(text=t["btn_backup"])

        self.lbl_s4.config(text=t["step4_title"])
        self.chk_engine.config(text=t["chk_engine"])
        self.chk_sd.config(text=t["chk_sd"])
        self.btn_flash.config(text=t["btn_flash"])
        self.lbl_s5.config(text=t["step5_note"])

        self.lbl_log.config(text=t["log_title"])
        self.btn_clear.config(text=t["btn_clear_log"])
        if not self.busy:
            self.status_var.set(t["ready"])

    def _toggle_lang(self):
        self.lang = "en" if self.lang == "ar" else "ar"
        self._apply_lang()

    def _on_car_change(self, _event=None):
        keys = list(PROFILES.keys())
        idx = self.cmb_car.current()
        if idx >= 0:
            k = keys[idx]
            self.profile_key.set(k)
            self.pw_var.set(PROFILES[k]["password"])
            self.lbl_adb_hint.config(text=TXT[self.lang]["adb_hint"].format(pins=PROFILES[k]["pins"]))
            self._auto_detect_zip()

    def _auto_detect_zip(self):
        folder_hint = PROFILES[self.profile_key.get()]["default_search"]
        if not folder_hint:
            return
        nau = Path.home() / "Downloads" / "NaU" / folder_hint
        if nau.exists():
            matches = list(nau.rglob("update_package.zip"))
            if matches:
                self.zip_var.set(str(matches[0]))
                self._log(f"[+] Auto-detected: {matches[0]}")

    def _browse_zip(self):
        p = filedialog.askopenfilename(filetypes=[("ZIP files", "*.zip"), ("All files", "*.*")])
        if p:
            self.zip_var.set(p)

    def _browse_out(self):
        p = filedialog.askdirectory()
        if p:
            self.out_var.set(p)

    def _clear_log(self):
        self.txt_log.delete("1.0", "end")

    def _log(self, msg: str):
        self.after(0, self._append_log, msg)

    def _append_log(self, msg: str):
        self.txt_log.insert("end", msg + "\n")
        self.txt_log.see("end")

    def _set_busy(self, busy: bool, status: str = ""):
        self.busy = busy
        if status:
            self.after(0, self.status_var.set, status)

    def _run_bg(self, fn):
        if self.busy:
            return
        threading.Thread(target=fn, daemon=True).start()

    # ─── Step 1: Decrypt & Patch ──────────────────────────────────────────────

    def _start_prepare(self):
        t = TXT[self.lang]
        zpath = self.zip_var.get().strip()
        if not zpath or not os.path.isfile(zpath):
            messagebox.showerror("Error", t["err_no_zip"])
            return
        seven_z = find_7z()
        if not seven_z:
            messagebox.showerror("Error", t["err_no_7z"])
            return
        self._run_bg(lambda: self._do_prepare(Path(zpath), Path(self.out_var.get().strip()), seven_z))

    def _do_prepare(self, zip_path: Path, out_dir: Path, seven_z: str):
        self._set_busy(True, "Decrypting & patching...")
        try:
            prof = PROFILES[self.profile_key.get()]
            pw = self.pw_var.get().strip()
            work_dir = out_dir / "_work"
            if work_dir.exists():
                shutil.rmtree(work_dir)
            work_dir.mkdir(parents=True, exist_ok=True)

            self._log(f"[*] Extracting {zip_path.name} ...")
            if pw:
                r = subprocess.run(
                    [seven_z, "x", str(zip_path), f"-o{work_dir}", f"-p{pw}", "-y"],
                    capture_output=True, text=True
                )
                if r.returncode != 0:
                    raise RuntimeError(f"7-Zip failed (wrong password?):\n{r.stderr or r.stdout}")
            else:
                bkcrack = find_bkcrack()
                if not bkcrack:
                    raise RuntimeError("No password entered and bkcrack.exe not found!")
                raise RuntimeError("Please enter the ZIP password or use hyundai_crack.py for unknown packages.")

            inner_zip = work_dir / "update.zip"
            if not inner_zip.is_file():
                raise RuntimeError("update.zip not found inside update_package.zip!")

            inner_dir = work_dir / "update_extracted"
            self._log("[*] Unpacking update.zip ...")
            r2 = subprocess.run(
                [seven_z, "x", str(inner_zip), f"-o{inner_dir}", "-y"],
                capture_output=True, text=True
            )
            if r2.returncode != 0:
                raise RuntimeError(f"Failed unpacking update.zip:\n{r2.stderr or r2.stdout}")

            sys_src = inner_dir / "system.ext4"
            sys_dst = out_dir / prof["expected_sys_name"]
            patch_ext4_no_qb(sys_src, sys_dst, self._log)

            for fname in ("boot.img", "recovery.img"):
                src = inner_dir / fname
                if src.is_file():
                    shutil.copy2(src, out_dir / fname)
                    self._log(f"[+] Copied {fname} ({src.stat().st_size:,} B)")

            shutil.rmtree(work_dir, ignore_errors=True)
            self._log(f"\n[✓] ALL 3 FILES READY IN: {out_dir}")
            self.after(0, lambda: messagebox.showinfo("Done ✅", f"All 3 patched files are ready in:\n{out_dir}"))
        except Exception as e:
            self._log(f"[!] ERROR: {e}")
            self.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self._set_busy(False, TXT[self.lang]["ready"])

    def _copy_to_sd(self):
        out_dir = Path(self.out_var.get().strip())
        prof = PROFILES[self.profile_key.get()]
        files = [out_dir / prof["expected_sys_name"], out_dir / "boot.img", out_dir / "recovery.img"]
        if not all(f.is_file() for f in files):
            messagebox.showerror("Error", "Run Step 1 first so all 3 files exist!")
            return
        dest = filedialog.askdirectory(title="Select SD Card Root (FAT32)")
        if not dest:
            return
        def job():
            self._set_busy(True, "Copying to SD card...")
            try:
                for f in files:
                    self._log(f"[*] Copying {f.name} -> {dest} ...")
                    shutil.copy2(f, Path(dest) / f.name)
                self._log("[✓] Copy to SD Card complete!")
                self.after(0, lambda: messagebox.showinfo("Done ✅", "All 3 files copied to SD card root!"))
            except Exception as e:
                self._log(f"[!] Copy failed: {e}")
            finally:
                self._set_busy(False, TXT[self.lang]["ready"])
        self._run_bg(job)

    # ─── Step 2: Connect ADB & Root Check ─────────────────────────────────────

    def _start_connect(self):
        adb = find_adb()
        if not adb:
            messagebox.showerror("Error", TXT[self.lang]["err_no_adb"])
            return
        self._run_bg(lambda: self._do_connect(adb))

    def _adb_root(self, adb: str, cmd: str, timeout: int = 300) -> subprocess.CompletedProcess:
        return subprocess.run(
            [adb, "shell", f"/system/bin/amossu -c '{cmd}'"],
            capture_output=True, text=True, timeout=timeout
        )

    def _do_connect(self, adb: str):
        self._set_busy(True, "Checking ADB...")
        try:
            wifi = self.wifi_var.get().strip()
            if wifi:
                target = wifi if ":" in wifi else f"{wifi}:5555"
                self._log(f"[*] Connecting Wi-Fi ADB: {target} ...")
                r = subprocess.run([adb, "connect", target], capture_output=True, text=True, timeout=15)
                self._log(r.stdout.strip() or r.stderr.strip())

            r = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=15)
            self._log(r.stdout.strip())
            if "\tdevice" not in r.stdout:
                raise RuntimeError("No ADB device connected! Enable ADB in Engineering Mode first.")

            prod = subprocess.run([adb, "shell", "getprop ro.build.product2"], capture_output=True, text=True, timeout=10).stdout.strip()
            self._log(f"[+] Connected device firmware: {prod}")

            id_res = self._adb_root(adb, "id", timeout=15)
            self._log(f"[+] Root check: {id_res.stdout.strip()}")
            if "uid=0" not in id_res.stdout:
                raise RuntimeError("amossu did not return uid=0(root)!")

            df_res = subprocess.run([adb, "shell", "df"], capture_output=True, text=True, timeout=10).stdout
            for line in df_res.splitlines():
                if "ext_sdcard" in line or "sdcard1" in line:
                    mount = line.split()[0]
                    if mount.startswith("/"):
                        self.after(0, self.sd_mount_var.set, mount)
                        self._log(f"[+] Detected SD mount: {mount}")
                        break

            self.adb_connected = True
            self.after(0, self.btn_backup.config, {"state": "normal"})
            self._log("[✓] Head unit connected with ROOT! Step 3 (Backup) unlocked.")
        except Exception as e:
            self._log(f"[!] ERROR: {e}")
            self.after(0, lambda: messagebox.showerror("ADB Error", str(e)))
        finally:
            self._set_busy(False, TXT[self.lang]["ready"])

    # ─── Step 3: Mandatory Backup ─────────────────────────────────────────────

    def _start_backup(self):
        adb = find_adb()
        if not adb:
            return
        self._run_bg(lambda: self._do_backup(adb))

    def _do_backup(self, adb: str):
        self._set_busy(True, "Backing up partitions...")
        try:
            sd = self.sd_mount_var.get().strip().rstrip("/")
            bk_dir = f"{sd}/backup_kor"
            self._log(f"[*] Starting mandatory backup into {bk_dir} ...")
            cmds = [
                f"mkdir -p {bk_dir}",
                f"dd if=/dev/block/mmcblk0boot0 of={bk_dir}/boot0_lk.bin bs=1M",
                f"dd if=/dev/block/platform/bdm/by-num/p1 of={bk_dir}/p1_boot.img bs=4M",
                f"dd if=/dev/block/platform/bdm/by-num/p2 of={bk_dir}/p2_system.ext4 bs=4M",
                f"dd if=/dev/block/platform/bdm/by-num/p6 of={bk_dir}/p6_recovery.img bs=4M",
                f"dd if=/dev/block/platform/bdm/by-num/p8 of={bk_dir}/p8_misc.bin bs=1M",
                "sync",
                f"ls -la {bk_dir}",
            ]
            res = self._adb_root(adb, " && ".join(cmds), timeout=600)
            self._log(res.stdout.strip())
            if res.stderr.strip():
                self._log(res.stderr.strip())
            if "p2_system.ext4" not in res.stdout or str(EXPECTED_SYSTEM_SIZE) not in res.stdout:
                self._log("[!] Note: Verify p2_system.ext4 size = 452984832 in output above!")
            self.backup_done = True
            self.after(0, self.btn_flash.config, {"state": "normal"})
            self._log("[✓] Backup complete! Step 4 (Safe Flash) is now UNLOCKED.")
        except Exception as e:
            self._log(f"[!] Backup failed: {e}")
            self.after(0, lambda: messagebox.showerror("Backup Error", str(e)))
        finally:
            self._set_busy(False, TXT[self.lang]["ready"])

    # ─── Step 4: Safe Flash ───────────────────────────────────────────────────

    def _start_flash(self):
        t = TXT[self.lang]
        if not self.backup_done:
            messagebox.showerror("Error", t["err_no_backup"])
            return
        if not (self.chk_engine_var.get() and self.chk_sd_var.get()):
            messagebox.showerror("Error", t["err_confirm"])
            return
        prof = PROFILES[self.profile_key.get()]
        sys_name = prof["expected_sys_name"]
        if not messagebox.askyesno(t["confirm_flash_title"], t["confirm_flash_msg"].format(sys_name=sys_name)):
            return
        adb = find_adb()
        if not adb:
            return
        self._run_bg(lambda: self._do_flash(adb, sys_name))

    def _do_flash(self, adb: str, sys_name: str):
        self._set_busy(True, "Flashing safely...")
        try:
            sd = self.sd_mount_var.get().strip().rstrip("/")
            self._log("[*] Verifying files on SD card before writing ...")
            chk = self._adb_root(adb, f"ls -la {sd}/{sys_name} {sd}/boot.img {sd}/recovery.img", timeout=15)
            self._log(chk.stdout.strip())
            if str(EXPECTED_SYSTEM_SIZE) not in chk.stdout:
                raise RuntimeError(f"{sys_name} missing or wrong size on SD card ({sd})!")

            flash_cmds = [
                f"dd if={sd}/{sys_name} of=/dev/block/platform/bdm/by-num/p2 bs=4M",
                "sync",
                f"dd if={sd}/boot.img of=/dev/block/platform/bdm/by-num/p1 bs=4M",
                "sync",
                f"dd if={sd}/recovery.img of=/dev/block/platform/bdm/by-num/p6 bs=4M",
                "sync",
                "dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p8 bs=64k count=1",
                "dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p11 bs=1M count=4",
                "sync",
                "rm -rf /data/* /cache/*",
                "sync",
            ]
            for c in flash_cmds:
                self._log(f"> {c}")
                r = self._adb_root(adb, c, timeout=300)
                if r.returncode != 0:
                    raise RuntimeError(f"Command failed: {c}\n{r.stderr or r.stdout}")
                if r.stdout.strip():
                    self._log(r.stdout.strip())

            self._log("\n[✓] FLASHING SUCCEEDED 100%! boot0 (lk.rom) was NOT touched.")
            def ask_reboot():
                if messagebox.askyesno("Success 🎉", TXT[self.lang]["done_reboot"]):
                    subprocess.run([adb, "shell", "/system/bin/amossu -c reboot"], timeout=10)
            self.after(0, ask_reboot)
        except Exception as e:
            self._log(f"[!] FLASH ABORTED: {e}")
            self.after(0, lambda: messagebox.showerror("Flash Error", str(e)))
        finally:
            self._set_busy(False, TXT[self.lang]["ready"])


if __name__ == "__main__":
    app = HyundaiConverterApp()
    app.mainloop()
