<div align="center">

**🌐 Language / اللغة:** **[English](FIRMWARE_ANALYSIS.md)** | **العربية 🇸🇦**

</div>

<div dir="rtl">

---

# تقرير التحليل الهندسي العكسي لفيرموير الشاشة: `STDGEN5\kor\hyundaiD`

هذا التقرير يشرح بالتفصيل الممل (ومن واقع فحص الملفات الحقيقية بايت ببايت) بنية فيرموير شاشات **Hyundai Mobis Standard Gen5 (`iGAS` / `IGAH`)** الموجود داخل مسار `STDGEN5\kor\hyundaiD\` لسيارات **Hyundai Grandeur IG (2018–2019)**.

---

## 📁 نظرة عامة على هيكلة ملفات التحديث (`Directory Structure`)

مجلد `hyundaiD` هو الحزمة الكاملة لتحديث الشاشات القياسية `Standard Gen5` اللي تشتغل بنظام **Android 4.2.2** على معالج **Telechips TCC8931**، وهذي خريطة الملفات اللي داخله:

</div>

```text
STDGEN5\kor\hyundaiD\update\
├── info.ini                     # توقيع RSA-2048 مشفر لتجزئة SHA-512 (حجمه 256 بايت بالضبط)
├── update.ini                   # ملف نصي صريح يتحكم بخطوات التحديث
├── checksum                     # بصمات SHA-512 لكل ملفات الحزمة
│
├── system\                      # مجلد تحديث نظام التشغيل الأساسي
│   ├── update_package.zip       # الحاوية الخارجية المشفرة بـ ZipCrypto (266,142,893 بايت)
│   ├── qb_data.sparse.img       # صورة قسم السبات السريع QuickBoot (5.3 MB)
│   ├── vr.inf                   # إعدادات الأوامر الصوتية Voice Recognition (VR)
│   ├── vr.md5                   # بصمة MD5 لحزمة الأوامر الصوتية
│   └── vr.sha                   # بصمة SHA لحزمة الأوامر الصوتية
│
├── gps\                         # تحديث شريحة الـ GPS
│   ├── gps.inf                  # ملف تعريف إصدار الـ GPS
│   └── gps_module.bin           # ملف فيرموير الـ GPS (561.7 KB)
│
├── micom\                       # تحديث المتحكم الدقيق للسيارة MICOM (بنزين/ديزل IG وهايبرد IGHEV)
│   ├── ig\
│   │   ├── micom.inf
│   │   └── micom_sw.bin
│   └── ighev\
│       ├── micom.inf
│       └── micom_sw.bin         # ملف سوفتوير الـ MICOM (1.0 MB)
│
└── modem\                       # ملفات تحديث مودم الاتصال الكوري Qualcomm MDM9615 (شبكة KT LTE)
    ├── partition.mbn            # جدول تقسيم ذاكرة المودم
    ├── sbl1.mbn                 # Secondary Bootloader 1
    ├── sbl2.mbn                 # Secondary Bootloader 2
    ├── rpm.mbn                  # Resource Power Manager firmware
    ├── appsboot.mbn             # بوتلودر المودم الداخلي (lk)
    ├── boot-oe-msm9615.img      # نواة Linux الخاصة بالمودم
    ├── 9615-cdp-image-*.yaffs2  # نظام ملفات المودم الأساسي (YAFFS2 rootfs)
    ├── 9615-cdp-usr-*.yaffs2    # ملفات مستخدم المودم (YAFFS2 usrfs)
    ├── dsp1_D_KT.mbn            # ملفات معالج الإشارة DSP لشبكة KT الكورية
    ├── dsp2_D_KT.mbn
    ├── dsp3_D_KT.mbn
    ├── NPRG9x15.hex             # مبرمج فلاش Qualcomm
    ├── modem.inf                # قائمة أقسام المودم
    └── modem_version.txt        # نص إصدار المودم
```

<div dir="rtl">

---

## ⚙️ تحليل ملف أوامر التحديث النصي (`update.ini`)

ملف `update.ini` مكتوب بنص صريح (`Plaintext`)، وهو اللي يقراه تطبيق التحديث داخل الشاشة (`HKMC_SwUpdate`) عشان يعرف وش يحدّث ووش يترك.

### أهم الإعدادات داخل الملف
| الخاصية (`Property`) | القيمة | وش تعني؟ |
| :--- | :--- | :--- |
| `CONFIG_PRODUCT_MODEL_TYPE` | `1` | يحدد إن النظام من فئة `Standard Gen5`. |
| `CONFIG_PRODUCT_SW_VERSION` | `HYUNDAID.KOR.0000.V141.260114` | رقم إصدار السوفتوير المستهدف (تاريخ البناء 14 يناير 2026). |
| `CONFIG_SYSTEM_UPDATE_TYPE` | `1` | يفعّل تحديث نظام التشغيل `System OS`. |
| `CONFIG_MODEM_UPDATE_TYPE` | `1` | يفعّل تفليش مودم `Qualcomm LTE`. |
| `CONFIG_GPS_UPDATE_TYPE` | `1` | يفعّل تحديث وحدة الـ `GPS`. |
| `CONFIG_MICOM_UPDATE_TYPE` | `1` | يفعّل تحديث معالج البوردة `MICOM`. |
| `VENDOR_CODE` | `1` | كود الشركة المصنعة (`0` = كيا، `1` = هيونداي). |

### مصفوفة القطع المستهدفة بالتحديث
السطر هذا يعلّم الشاشة أي القطع بتتحدث بهالحزمة (`1` = يتحدث، `0` = يتخطاه):

</div>

```ini
// 1.SYSTEM  2.DAB  3.MODEM  4.GPS  5.DMB  6.EXT.KEYBOARD  7.HDRADIO  8.SXM  9.EXT.CDP  10.MICOM
$hyundaiD_KOR : {1, 0, 1, 1, 0, 0, 0, 0, 0, 1}
```

<div dir="rtl">

### قائمة البرامج اللي يحفظ النظام إعداداتها قبل التحديث
وقت التحديث العادي، الشاشة تاخذ نسخة من إعدادات المستخدم لهالحزم عشان ما تضيع محطاته وأرقامه:
* **خدمات `Bluelink / Telematics`:** `com.hkmc.telematics`, `com.hkmc.telematics.app.ev`, `com.hkmc.telematics.app.phev`
* **تطبيق الخرائط والملاحة:** `com.mnsoft.navi`
* **البلوتوث والميديا:** `com.android.bluetooth`, `com.SoundHound`, `com.daudio.av.app.cmmb`
* **إعدادات الشاشة والأسماء:** `com.android.settings`, `com.android.providers.contacts`, `com.hkmc.system.app.homesetting`
* **المساعد الصوتي والكيبوردات:** `com.Kakaoi` (مساعد كاكاو الكوري)، `com.android.inputmethod.korean`, `com.android.inputmethod.latin`

---

## 🔒 تشريح حاوية النظام المشفرة (`system\update_package.zip`)

### وش داخل `update_package.zip`؟
لما نفحص الأرشيف الخارجي (`266,142,893 بايت`) نلقى داخله ملفين بس:
* **`otacerts.zip`** (`1,203 بايت` قبل التشفير / `1,215 بايت` مشفر): داخله شهادة `daudio.x509.pem` المطابقة لمفتاح `/res/keys` داخل الـ `Recovery`.
* **`update.zip`** (`266,141,312 بايت` قبل التشفير / `266,141,324 بايت` مشفر): حزمة نظام الأندرويد الموقّعة واللي داخلها `lk.rom`, `boot.img`, `recovery.img`, `splash.img`, و `system.ext4`.

### كيف عرفنا ثغرة التشفير من الـ `ZIP Header`؟

</div>

```text
File name:         update.zip
Uncompressed size: 266141312 bytes
Compressed size:   266141324 bytes
Compression type:  0 (Stored / Uncompressed)
Flag bits:         0x9 (Bit 0 = Encrypted; Bit 3 = Data Descriptor present)
```

<div dir="rtl">

> **ملاحظة ذهبية:** شف الفرق بين الحجم المضغوط والحجم الأصلي: **12 بايت بالملّي!**
> هذي البصمة الصريحة لتشفير **`Traditional PKWARE ZipCrypto`** القديم (مهو `AES-256`).
>
> ولأن ملف `otacerts.zip` يبدأ بهيدر `ZIP` قياسي معروف من 10 بايت (`50 4B 03 04 ...`) وبعده بايتين لتاريخ الملف بصيغة `MS-DOS`، قدرنا نستخدم هجوم `Known-Plaintext Attack` بأداة `bkcrack` ونطلّع مفاتيح التشفير الداخلية الثلاثة (**`43043bc0 37d3884a ef0cc88c`** لإصدار `V141 KOR`) ونفك الحزمة كاملة بدون ما نحتاج الباسورد أصلاً!

---

## 🛠️ تشريح بارتشن النظام (`system.ext4` — القسم `p2`)

بعد فك `update.zip` يطلع لنا ملف النظام `system.ext4` بحجم **`452,984,832 بايت` (`432.00 MiB` بالضبط، مهو `453 MiB` ولا `1.5 GB` زي ما كان يشاع!)**، مبني بحجم بلوك `4096` وحجم `Inode = 256` ومكانه في شريحة الـ `eMMC` هو القسم **`p2`**.

### أهم المجلدات والملفات داخل `system.ext4`

</div>

```text
system.ext4 (p2 - 432 MiB)
├── app2\                      # تطبيقات النظام الثانوية (ملاحظة: الكوري يركّب التطبيقات الأساسية من p10 /part2/app!)
│   ├── HKMC_Climate.apk       # واجهة التكييف والمناخ على الشاشة
│   └── Settings.apk           # تطبيق الإعدادات
├── bin\
│   └── amossu                 # أداة الروت المدمجة من المصنع! (صلاحيات 06755 setuid/setgid root)
├── framework\                 # مكتبات وموارد النظام الأساسية
│   ├── framework-res.apk      # موارد أندرويد (بالكوري فيها en/ko بس؛ وبالخليجي MES فيها ar و ar-EG!)
│   ├── hkmc-res.apk           # موارد واجهة هيونداي/كيا
│   ├── automotive.jar         # مكتبة التخاطب مع الشبكة الداخلية للسيارة
│   ├── automotive-service.jar # خدمات السيارة الأساسية (5.4 MB)
│   └── com.infobank.jar       # مكتبة Telematics / Infobank
├── onebin\                    # مجلد تخصيص الفئات (عشان نفس الروم يشتغل على البنزين/الديزل والهايبرد)
│   ├── ig_kr\                 # إعدادات غراندور بنزين وديزل (IGAS)
│   └── ighev_kr\              # إعدادات غراندور هايبرد (IGAH)
├── key_3000000.psr            # ملف تعريف أزرار الطبلون (مطابق 100% بين الكوري والخليجي!)
├── key_921600.psr
└── build.prop                 # ملف خصائص النظام الرئيسي
```

<div dir="rtl">

### تخصيص فئة السيارة تلقائياً (`onebin/`)
عشان شركة `Mobis` توحّد ملف التحديث، حطت مجلد `onebin/` بحيث الشاشة تحمّل ملف `mobis.prop` المناسب لنوع مكينة السيارة:
* **`ighev_kr/mobis.prop` (لغراندور هايبرد — `IGAH`):**

</div>

```properties
ro.product.name=ighev_kr
ro.product.device=daudioplus_ighev_kr
ro.product.vehicleinfo1=IGAH
ro.product.opt.hybrid_vr=true
ro.daudio.telematics.features=1111001111011111111011
```

<div dir="rtl">

* **`ig_kr/mobis.prop` (لغراندور بنزين وديزل — `IGAS`):**

</div>

```properties
ro.product.name=ig_kr
ro.product.device=daudioplus_ig_kr
ro.product.vehicleinfo1=IGAS
ro.product.opt.hybrid_vr=true
ro.daudio.telematics.features=1110001111111111111011
```

<div dir="rtl">

*(تصحيح تقني دقيق: كلا المجلدين `ig_kr` و `ighev_kr` في إصدار `V141` مفعل فيهم `ro.product.opt.hybrid_vr=true`؛ الفرق الحقيقي بينهم هو متغير `ro.product.vehicleinfo1` = `IGAS` مقابل `IGAH` والخانة الرابعة في `ro.daudio.telematics.features`).*

### معادلة استخراج باسورد الأرشيف (`Double-SHA512`)
الشاشة نفسها تفتح ملف `update_package.zip` عن طريق دمج **10 قيم بالضبط** بالترتيب من ملف `build.prop` (انتبه إن اللغة `ko` والدولة `KR` متغيرين منفصلين مو مدموجين كـ `ko_KR`!):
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

بعد دمجها بنص واحد وتطبيق `SHA512_UPPER` مرتين ورى بعض، تاخذ الشاشة الخانات من `[10:38]` (28 حرف) فيطلع الباسورد الحقيقي بالملي:
👉 **`DE4453F2728293C3A5B3026051FB`**

---

## 🔍 تشريح البوتلودر (`lk.rom` وقسم الهاردوير `mmcblk0boot0`)

من خلال التحليل الثابت لملف `lk.rom` (`443,612 بايت` بالكوري `V141`، و `452,116 بايت` بالخليجي `V142`) مع مطابقته للنسخة المسحوبة فعلياً من شريحة الـ `eMMC` (`BOOT1.BIN`), اتضحت الخريطة الحقيقية للإقلاع:

### 1. خريطة قسم البوت الخام `mmcblk0boot0` (`BOOT1.BIN`)
ملف `lk.rom` **ما ينكتب من بداية الصفر `0x0`** في قسم البوت، بل يسبقه مرحلتين حساسة جداً:
* **`0x000000 .. 0x0001FF` (`512 بايت`):** ترويسة المعالج `Telechips Boot Header` (ومسجل فيها عنوان التحميل `0x82000000` وطول تهيئة الرام `0x9B8` وطول البوتلودر `0x6C4DC`).
* **`0x000200 .. 0x000BB7` (`2,488 بايت`):** كود تهيئة الرام والترددات **`DRAM / Clock Init`** المخصص لهاردوير البوردة.
* **`0x000C00 .. 0x06D0DB` (`443,612 بايت`):** هنا يجي كود البوتلودر **`lk.rom`** (`Little Kernel`) صافي وبدون أي تشفير!

*(وهذا يفسّر ليش كتابة ملف `lk.rom` لحاله من الصفر في مبرمجة الـ `eMMC` يموت البوردة فوراً، وليش إبقاء `BOOT1` الكوري بدون لمس هو الخيار الأضمن `100%`).*

### 2. ليش الأزرار ووضع `Fastboot` ما يشتغلون إذا تعثرت الشاشة؟
داخل كود `lk.rom` لقينا 3 مسارات فحص وقت الإقلاع:

</div>

```text
[DEBUG] U-Boot Recovery Button pushed ....
###### TCC GPIOF-26-27 (%d)-(%d) #######
[cleinsoft aboot] %s GPIO_BOOT_OK low for fastboot mode!
Enter Any Key goto FASTBOOT_MODE
```

<div dir="rtl">

* **أزرار الـ `Recovery` (`GPIOF[26]` / `GPIOF[27]`):** أزرار الطبلون الأمامية بشاشات `Mobis Gen5` تمر عبر شريحة **`MICOM`** الخارجية ومو موصولة مباشرة بأرجل المعالج هذي؛ وعشان كذا الضغط على أزرار الواجهة ما يفتح الريكفري.
* **وضع `Fastboot` (`SIGBYAHONG_FASTBOOT_LINUX_TCC893X_V2.000`):** ما يشتغل بالـ `USB` إلا إذا تلف قسم `p1 (boot)` نفسه (`Reverting to fastboot mode`)، أو انسحبت رجل الهاردوير **`GPIO_BOOT_OK`** على البوردة للأرضي (`LOW`)، أو وصلك أمر عبر منفذ السيريال الداخلي **`UART`** (`Enter Any Key goto FASTBOOT_MODE`). وبما إن `p1` في حالة الـ `QuickBoot Loop` سليم، البوتلودر يقلع عادي ولا يدخل `Fastboot` أبداً.

### 3. مقارنة `KOR lk.rom` مع `MES lk.rom` — السر الحقيقي للـ `QuickBoot`
لما قارنّا ملف `lk.rom` الكوري مع ملف `lk.rom` الخليجي تبيّن السبب الجذري لتعارض السبات السريع:
* **`MES lk.rom` (`452,116 بايت`):** يحتوي بداخله على محرك إقلاع السبات السريع الكامل (`QB: Start Loading QuickBoot Image!!!` + `snapshot_boot...`).
* **`KOR lk.rom` (`443,612 بايت`):** **خالي تماماً (`0` نتائج)** من كود تحميل صورة الـ `QuickBoot`! يعني البوتلودر الكوري أصلاً ما فيه ميزة استئناف الـ `Snapshot`، ولهالسبب يدخل النظام الخليجي بدوامة إعادة تشغيل كل 3 دقايق إذا بقى `ro.QB.enable=1` مفعلاً على البوتلودر الكوري.

### 4. بروتوكول الإنقاذ المدمج `Telechips FWDN`
البوتلودر يحتوي داخلياً (عند `0x6155E` و `0x622F0`) على محرك بروتوكول **`FWDN (Firmware Downloader)`** الخاص بشركة `Telechips` لتفليش الذاكرة عبر `USB OTG`:
* `===== FWDN Session Start! =====`
* `[FWDN\t] Write Code Completed`
* `fwdn_mmc_update_bootloader`

---

## 🔏 بوابتي التشفير والتوقيع (`HKMC_SwUpdate` مقابل `Recovery`)

الفحص العكسي لتطبيق الأندرويد ولبرنامج الـ `Recovery` (`sbin/recovery`) أثبت حقيقة حاسمة كانت تخلي كل محاولات تعديل وتوقيع `update.zip` تفشل: **الشاشة فيها بوابتين فحص منفصلتين بمفتاحين `RSA 2048-bit` مختلفين تماماً!**

1. **البوابة الأولى — داخل الأندرويد (`HKMC_SwUpdate.odex`):**
   * تستخدم مفتاح `RSA-2048` عام مدمج داخل كود الجافا (`e=3`, يبدأ بـ `d5007f09...`) لفك تشفير `info.ini` وفحص بصمات `SHA-512`، **وبنفس الوقت تفحص تطابق المنطقة والموديل** (`hyundaiD_kr` مقابل `ig_me`) فترفض التحديث الخليجي فوراً.
2. **البوابة الثانية — داخل الـ `Recovery` (`sbin/recovery` + `/res/keys`):**
   * تفحص التوقيع الكامل لملف `update.zip` مقابل المفتاح المخزن داخل `/res/keys` (المطابق لشهادة `daudio.x509.pem` داخل `otacerts.zip`، واللي يبدأ بـ `a4b3e938...`):
     * **بيانات الشهادة الرسمية:** `C=KR, ST=Gyeonggi-Do, L=Yongin-Si, O="Hyundai Mobis Co., Ltd.", OU=Multi SW Flatform Engr, CN=Daudio, emailAddress=bslim@mobis.co.kr` *(لاحظ حتى الغلطة المطبعية الطريفة حقت مهندس موبيس بشهادتهم الرسمية: كاتب `Flatform` بالـ F بدل `Platform`! 😄)*
     * **صلاحية الشهادة:** من `7 أبريل 2015` إلى `23 أغسطس 2042` (`sha1WithRSAEncryption`, `RSA 2048-bit`).

وعشان كذا مستحيل تزوّر توقيع الحزمة بدون المفتاح الخاص لشركة `Mobis` — بينما الدخول عن طريق **`ADB`** وتشغيل `/system/bin/amossu` يتخطى البوابتين نظامياً وبثواني!

---

## 📦 حزم موارد الخرائط (`BIN\G40\*.npkg`)

داخل ملفات الخرائط على كرت الـ `SD Card` في مسار `BIN\G40\` (مثل ملف `oem_std5_ecn_kmc.npkg` بحجم `34.6 MB`):
* **التوقيع السحري (`Magic Bytes`):** `50 52 4E 4D` (بالـ ASCII حروف: **`PRNM`**).
* **ترويسة الملف:** تحتوي على تاريخ ووقت البناء بنص واضح (مثل `2025/07/02 17:05:55`).
* **وظيفتها:** حزم رسوميات ومكتبات رندر خاصة بتطبيق الملاحة `com.mnsoft.navi` يقراها مباشرة من كرت الـ `SD Card` وقت تشغيل الخريطة.

</div>
