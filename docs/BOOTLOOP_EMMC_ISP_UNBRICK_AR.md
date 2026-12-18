<div align="center">

**🌐 Language / اللغة:** **[English](BOOTLOOP_EMMC_ISP_UNBRICK.md)** | **العربية 🇸🇦**

</div>

<div dir="rtl">

---

# دليل الطوارئ والإنقاذ: حل مشكلة الـ `Bootloop` كل 3 دقايق عبر `1-Bit eMMC ISP` (`XGecu T48`)
## Hyundai Mobis Standard Gen5 Navigation (`iGAS` / `Telechips TCC8931`)

> **تنبيه مهم — مين اللي يحتاج هذا الشرح؟**
> هذا الشرح مخصص **بس للي شاشته طاحت فعلياً بـ `Bootloop`** وتعيد التشغيل كل ~3 دقايق (`Preparing Quick Boot Image -> Making Quickboot Image -> extract_qb_data -> Reboot`) وانقطع عليها اتصال الـ `ADB`!
>
> **إذا شاشتك الكورية شغّالة طبيعي الحين وتبي تعرّبها:** **لا تقرأ هذا الملف ولا تشتري مبرمجة `eMMC` ولا تفك مسمار واحد!** ارجع للدليل البرمجي السهل هنا: **[`docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md`](KOR_TO_MES_CONVERSION_GUIDE_AR.md)**.

---

## 1. السبب الهندسي لمشكلة الـ `QuickBoot Bootloop`

من خلال الفحص الجنائي لنسخة `Full Dump` (`8 GB`) مسحوبة من شاشة **`Hyundai Grandeur IG (2018–2019)`** (`PCB: D_AUDIO+ MAIN_DUAL`, `P/N: M3042001513`) كانت عالقة بالبوت لوب، تبيّن إن المشكلة سببها حاجتين مجتمعة:

1. **تعارض خاصية السبات السريع (`ro.QB.enable=1`):**
   ملف النظام الخليجي الخام (`MES V142`) يجي مفعل فيه `ro.QB.enable=1`، بينما البوتلودر الكوري الأصلي (`mmcblk0boot0` / `lk.rom`) مصمم على `ro.QB.enable=0`. أول ما يشتغل الأندرويد يبدأ يبني صورة السبات (`Making Quickboot Image`) ويعيد التشغيل للريكفري عشان يفك `qb_data`، وهناك يفشل التوافق مع البوتلودر الكوري وتدخل الشاشة بدوامة إعادة تشغيل كل 3 دقايق.
2. **الأمر العالق في قسم `p8 (misc)`:**
   أول ما تبدأ دورة الـ `QuickBoot`، يكتب النظام الأمر النصي هذا داخل قسم `p8 (misc)` عند العنوان `0x40814000`:
   `boot-recovery --extract_qb_data_only --locale=en_US`
   وطول ما هذا الأمر موجود داخل `p8 (misc)`، البوتلودر بيجبر الشاشة ترجع للريكفري في كل تشغيلة حتى لو غيرت ملف `system` لحاله — وعشان كذا **تصفير بداية `p8 (misc)` خطوة أساسية لكسر الحلقة نهائياً**.

### ليش نخلي البوتلودر الكوري `BOOT1` (`lk.rom`) بدون لمس؟
قسم الهاردوير `mmcblk0boot0` (`BOOT1.BIN` بحجم `16 MB`) ما يبدأ بملف `lk.rom` من الصفر `0x0`، بل مقسّم كذا:
* `0x000000 .. 0x0001FF`: ترويسة الإقلاع `Telechips Boot Header` (`target=0x82000000`, `init_len=0x9B8`, `lk_len=0x6C4DC`)
* `0x000200 .. 0x000BB7`: كود تهيئة الرام والترددات **`DRAM / Clock Init`** الخاص بالبوردة الكورية (`2,488 bytes`)
* `0x000C00 .. 0x06D0DB`: ملف **`lk.rom`** الكوري الأصلي (`443,612 bytes`، وبصمته `SHA-256: 399ad4150d12bf6323ae59579ea2a3c1a3518ab4042f7aab96506979d80b635e`)

لو أحد كتب ملف `MES lk.rom` (`452,116 bytes`) مباشرة على `BOOT1` بيمسح الهيدر وكود الـ `DRAM Init` وتموت البوردة فوراً (`Hard Brick`). بينما ترك `BOOT1/BOOT2` الأصلي بدون لمس مع تعطيل `ro.QB.enable=0` في `system` وتصفير `p8 (misc)` يعطيك إقلاع مستقر `100%` وبنسبة مخاطرة **`0%`**!

---

## 2. خريطة تقسيمات الذاكرة الدقيقة (`MBR + Extended EBR`)

شريحة الـ `eMMC` بحجم `8 GB` (`7,818,182,656 bytes` لقسم `User Area`) تستخدم جدول **`MBR + 11 Extended EBRs`** (مهو `GPT`). انتبه إن أغلب الأقسام تبدأ بإزاحة `+0x4000` (`16 KB`) عن حدود الـ `64 KB`:

| القسم | الاسم والوظيفة | بداية البايت (`Hex`) | نهاية البايت (`Hex`) | الحجم | عنوان الـ `EBR` السابق له |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `boot0` | `BOOT1` (`Header + DRAM + lk.rom`) | `0x00000000` | `0x00FFFFFF` | `16.00 MB` | قسم هاردوير مستقل |
| `boot1` | `BOOT2` (نسخة مطابقة من `BOOT1`) | `0x00000000` | `0x00FFFFFF` | `16.00 MB` | قسم هاردوير مستقل |
| **`p1`** | `boot` (`Kernel + Ramdisk`) | `0x000004000` | `0x001003FFF` | `16.00 MB` | `Primary MBR [0]` |
| **`p2`** | `/system` (`ext4`) | `0x001004000` | `0x01C003FFF` | `432.00 MB` | `Primary MBR [1]` |
| **`p3`** | `/data` (`ext4`) | `0x01C004000` | `0x038003FFF` | `448.00 MB` | `Primary MBR [2]` |
| **`p5`** | `/cache` (`ext4`) | `0x038008000` | `0x03F007FFF` | `112.00 MB` | `0x038004000` |
| **`p6`** | `recovery` (`Raw Recovery Image`) | `0x03F00C000` | `0x04000BFFF` | `16.00 MB` | `0x03F008000` |
| **`p7`** | `splash` (شعار الإقلاع `BMP`) | `0x040010000` | `0x04080FFFF` | `8.00 MB` | `0x04000C000` |
| **`p8`** | `misc` (`Bootloader Control Block`) | `0x040814000` | `0x040C13FFF` | `4.00 MB` | `0x040810000` |
| **`p9`** | `tcc` (`tcc_klog`) | `0x040C18000` | `0x041017FFF` | `4.00 MB` | `0x040C14000` |
| **`p10`** | `snapshot` (صورة الـ `QuickBoot`) | `0x04101C000` | `0x04D01BFFF` | `192.00 MB` | `0x041018000` |
| **`p11`** | `/qb_data` (`ext4` — محاذى لـ `64K`) | `0x04D020000` | `0x05101FFFF` | `64.00 MB` | `0x04D01C000` |
| **`p12`** | `/storage/upgrade` (`ext4`) | `0x051024000` | `0x071023FFF` | `512.00 MB` | `0x051020000` |
| **`p13`** | `/storage/mymusic_actual` (`ext4`) | `0x071028000` | `0x149027FFF` | `3456.00 MB` | `0x071024000` |
| **`p14`** | `/storage/vr` (`ext4`) | `0x14902C000` | `0x1BC02BFFF` | `1840.00 MB` | `0x149028000` |
| **`p15`** | `/storage/log` (`ext4`) | `0x1BC030000` | `0x1D1FFFFFF` | `351.81 MB` | `0x1BC02C000` |

---

## 3. خريطة نقاط اللحام الـ 6 المفحوصة (`D_AUDIO+ MAIN_DUAL` — `M3042001513`)

**القطع المطلوبة:** مبرمجة `XGecu T48 [TL866-3G]` + محول `XGecu EMMC_ISP (VER 1.00 / 2024 VER 2.00)` (البوردة الخضراء مع كيبلها الأسود أبو 10 أسلاك مقصّر لطول **`8–10 cm`** — **انتبه لا تستخدم الكيبل الملون العادي حق الـ SPI!**).

</div>

![Verified eMMC ISP Pinout](images/D_AUDIO_PLUS_MAIN_DUAL_ISP_PINOUT.png)

<div dir="rtl">

| الإشارة | ترتيب السلك على المحول الأخضر (`VER 2.00` من اليمين لليسار) | نقطة اللحام الدقيقة على بوردة الشاشة |
| :---: | :---: | :--- |
| **`VCC (2.8V)`** | سلك `1` (`VCC`) | الطرف العلوي للفيوز الأسود **`F300`** (بين `C947` و `R339`) |
| **`VCCQ (1.8V)`** | سلك `2` (`VCCQ`) | النقطة الذهبية الدائرية (`via`) مباشرة فوق `R310`/`R313` (تحت حرف `'I'` بكلمة `MAIN`) |
| **`GND`** | سلك `3` و `5` (`Gnd`) | الدائرة الأرضية الفضية أم 5 ثقوب جنب `C205`/`CN1100` *(خلّ الثلاثي `Gnd-CLK-Gnd` ملتصقين بدون شق)* |
| **`CLK`** | سلك `4` (`CLK`) | النقطة الذهبية الدائرية المنفردة (`via`) فوق `C325` (بين `R300` و `C303`) |
| **`CMD`** | سلك `6` (`CMD`) | النقطة الذهبية الدائرية (`★ via`) فوق `C314` (متصلة `0 Ω` بالطرف السفلي لـ `R310` وأسهل باللحام) |
| **`DAT0 (D0)`** | سلك `10` (`D0`) | الطرف الأيمن لـ **المقاومة الأفقية الوسطى** (الثانية من 3) يسار الكريستالة `X300` |
| `D3, D2, D1` | أسلاك `7, 8, 9` | **لا توصلها نهائياً** — قص أطرافها المعدنية أو اعزلها بتيب عشان ما تلمس البوردة! |

> **تحذير خطير بخصوص الكهرباء:** افصل فيش الـ **`12V`** الخارجي عن البوردة نهائياً! المبرمجة هي اللي بتغذي شريحة الـ `eMMC` بجهد `2.8V` و `1.8V` بأمان والمعالج طافي (`0V`). وافحص بالأفوميتر (وضع الجرس) إنه ما فيه شورت بعد اللحام وقبل تشبك سلك الـ `USB`.

---

## 4. إعدادات برنامج `Xgpro v13.16` وخطوات القراءة والتفليش

### 4.1 ملاحظة مهمة لمحول `EMMC_ISP VER 2.00`
الإصدار الجديد من المحول الأخضر (`2024 VER: 2.00`) مبرمج من المصنع بهوية `ADP_EMMC_BGA153`. لو اخترت بروفايل `@ISP` وطلع لك تنبيه `Adapter not matched, use: ADP_EMMC_ISP / Current adapter: ADP_EMMC_BGA153`، بس غيّر اختيار الشريحة في `Select IC` إلى:
👉 **`AUTO-EMMC_1B_1.8V @BGA153`** — بيشتغل معك المحول الجانبي فوراً وبسرعة ثابتة **`2.4 MB/s`**.

### 4.2 الخطوة الأولى — سحب نسخة احتياطية كاملة (`READ`)
في تبويب **`Options`** بالأسفل:
* شل الصح عن `Read all and Save to ONE_KEY_GHOST project` وعن `Abandon last blank data of blocks, when read`.
* خلّ السرعة `MAX Speed Select` = **`20 MHZ`**.
* خلّ الجهد `Set VCCQ voltage` = `VCC=3.0V VCCQ=1.8V`، وفي `Fine adjust voltage` نقص الفولت `VCC - 0.2V` (عشان يصير **`2.8V`** صافي) واترك `VCCQ + 0.0V` (`1.8V`).
* حط صح على `BOOT 1` و `BOOT 2` و `User Area` (`Single File Mode -> Read ALL`) و `Extented CSD (ECSD)`.
* اضغط **`READ`** واحفظ ملفاتك الأربعة كاملة (`BOOT1.BIN`, `BOOT2.BIN`, `ECSD_CSD.BIN`, `UserData.BIN`).

### 4.3 الخطوة الثانية — تجهيز ملفات التفليش المحاذاة لـ `64 KB`
بما إن وضع `Multiple Partition` في برنامج `Xgpro` يشترط محاذاة العناوين على مضاعفات **`64 KB` (`0x10000`)** بينما أقسام هيونداي تبدأ بإزاحة `+0x4000`، استخدم أدوات [`patch_mes_system.py`](../patch_mes_system.py) و [`igas_emmc_isp_tool.py`](../igas_emmc_isp_tool.py) عشان تبني ملفين مدمجين محاذيين لـ `64 KB` بالملّي من نفس ملف `UserData.BIN` حقك (بحيث يحافظ على ذيل `p1` وكل جداول الـ `EBR` وشعار `p7`):
</div>

```bash
# 1. عمل الباتش لملف system.ext4 الخليجي لتعطيل QuickBoot (ro.QB.enable=0)
python patch_mes_system.py system.ext4 -o 07_system_MES_NO_QB.ext4

# 2. توليد ملفات ext4 نظيفة متوافقة مع كيرنل Android 4.2.2 (عن طريق Linux أو WSL)
UUID="57f8f4bc-abf4-655f-bf67-946fc0f9f25b"
FEATS="^64bit,^metadata_csum,^flex_bg,^huge_file,^dir_nlink,^extra_isize,^uninit_bg,^ext_attr,^dir_index,has_journal,resize_inode,filetype,extent,sparse_super,large_file"

truncate -s 469762048 p3_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/data"    -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p3_clean.ext4
truncate -s 117440512 p5_clean.ext4  && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/cache"   -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p5_clean.ext4
truncate -s  67108864 p11_clean.ext4 && mke2fs -F -t ext4 -b 4096 -i 16384 -I 256 -m 0 -U "$UUID" -M "/qb_data" -O "$FEATS" -E lazy_itable_init=0,lazy_journal_init=0 p11_clean.ext4

# 3. تجميع الملفيْن الجاهزيْن لبرنامج Xgpro بمحاذاة 64KB
python igas_emmc_isp_tool.py build-xgpro \
    --userdata UserData.BIN \
    --system 07_system_MES_NO_QB.ext4 \
    --recovery recovery.img \
    --clean-data p3_clean.ext4 \
    --clean-cache p5_clean.ext4 \
    --clean-qbdata p11_clean.ext4 \
    --out-dir ./XGPRO_READY_TO_FLASH
```

<div dir="rtl">

### 4.4 الخطوة الثالثة — الكتابة على الشريحة (`PROG.`)
في تبويب **`Options`**:
1. **قسم `1. Operation Options`:** حط صح على `Verify After Programming` وعلى **`Skip of blank data when programming`** (يختصر الوقت لـ ~6 دقايق بس!).
2. **قسم `2. Reading / Erasing / Programming Options`:** **شل الصح تماماً عن `BOOT 1` و `BOOT 2` و `ECSD` و `CSD`** — خلّ الصح **على `User Area` بس**!
3. **قسم `3. Erase / Blank Check`:** **شل الصح تماماً عن `Erase Before Programming`** *(مهم جداً! لو نسيته شغّال على `ALL` بيمسح جدول الـ `MBR` والشريحة كلها!)*.
4. **قسم `4. Multiple Partition`:** اختر **`Multiple Partition (Address aligned by 64K)`** وحط صح على **`<1>` و `<2>` بس**:

| الخانة | `Start Address` | `End Address` | `File Name` | الحجم المحسوب |
| :---: | :---: | :---: | :--- | :---: |
| ✅ `<1>` | `00 0100 0000` | `00 40A1 FFFF` | `PART1_SYS_DATA_REC_MISC.BIN` | `1,042,560 KB` |
| ✅ `<2>` | `00 4D02 0000` | `00 5101 FFFF` | `PART2_QBDATA_CLEAN.BIN` | `65,536 KB` |

اضغط **`PROG.`** ولما يطلع لك **`Programming EMMC : Succeeded`**, افصل سلك الـ `USB` أول، وفك الأسلاك الـ 6 بهدوء ونظّف مكان الفلكس بكحول `IPA`، وجمّع الشاشة وركّب كرت الـ `SD Card` حق خرائط الشرق الأوسط — ومبروك عليك رجعة الشاشة!

</div>
