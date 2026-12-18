<div align="center">

**🌐 Language / اللغة:** **[English](KOR_TO_MES_CONVERSION_GUIDE.md)** | **العربية 🇸🇦**

</div>

<div dir="rtl">

---

# الدليل الكامل لتعريب وتحويل الشاشة الكورية إلى الشرق الأوسط `KOR → MES` (برمجياً بدون فك)
## Hyundai Mobis Standard Gen5 Navigation (`iGAS` / `Telechips TCC8931`)

هذا هو **الدليل الأساسي البرمجي** لتحويل شاشة **Hyundai Grandeur IG (2018–2019)** الوارد الكوري (`KOR`) الشغّالة طبيعي إلى فيرموير **الشرق الأوسط (`MES`) الرسمي الكامل**:
- واجهة وقوائم وكيبورد **عربي وإنجليزي** رسمي من الوكالة.
- ترددات راديو الخليج (`FM/AM` بالخطوات الخليجية الصحيحة).
- **تطبيق الملاحة وخرائط الشرق الأوسط الرسمية** (`STD5M.MES.HMC` / `MES.18.50.53...`).
- **بدون فك ديكور، وبدون لحام، وبدون مبرمجة `eMMC`، وصفر `Bootloop`** إذا مشيت على الخطوات بالترتيب!

> **ملاحظة:** إذا أنت مفلّش من قبل ملف `system.ext4` خام بدون باتش (`ro.QB.enable=1`) وعلّقت معك الشاشة تعيد التشغيل كل 3 دقايق (`Preparing Quick Boot Image`)، رح لقسم الطوارئ المستقل هنا: **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md`](BOOTLOOP_EMMC_ISP_UNBRICK_AR.md)**.

---

## 1. المتطلبات والتأكد من توافق شاشتك

1. **تأكد من جيل الشاشة عندك:**
   * من الشاشة ادخل على **Settings → General → SW Info**.
   * لازم تكون شاشتك الكورية من فئة **Standard Gen5 (`STDGEN5` / `iGAS` أو `IGAH`)** بمعالج `Telechips TCC8931` ونظام `Android 4.2.2` (مثل إصدار `IG.KOR.SOP...STD_H` أو `HYUNDAID.KOR.SOP.V141.260114.STD_H`).
   * *انتبه: هذا الشرح ما يخص الشاشات العريضة `Gen5W`.*
2. **الأغراض اللي تحتاجها:**
   * لابتوب `Windows` مثبت عليه **Python 3.8+**، وأدوات **[Android Platform Tools (`adb`)](https://developer.android.com/tools/releases/platform-tools)**، وبرنامج **[7-Zip](https://www.7-zip.org/)**، وأداة **[bkcrack](https://github.com/kimci86/bkcrack)**.
   * **سلك `USB` يدعم نقل البيانات (Data Cable)** تشبكه بين اللابتوب ومنفذ الـ `USB` حق الميديا بالكونسول الوسطي (أو نقطة اتصال `Wi-Fi Hotspot` من جوالك/لابتوبك لو تبي تشتغل عبر `Wi-Fi ADB`).
   * **كرت ذاكرة `SD Card` (حجم `16 GB` أو `32 GB` مفرمت بصيغة `FAT32`)** عشان نحفظ عليه الـ `Backup` ونحط ملفات التفليش والخرائط.
   * حزمة تحديث **أزيرا الشرق الأوسط الرسمية (`2017_19_Azera_ME`)** محمّلة من برنامج **Hyundai Navigation Updater** على كمبيوترك (وهي الحزمة المطابقة لهاردوير `Grandeur IG 2018–2019`).

> **تنبيه مهم قبل تبدأ:** التحويل من `KOR` إلى `MES` يلغي الخدمات المخصصة لشبكات كوريا بس (مثل تلفزيون `DMB` الكوري، وخدمة `Korean Bluelink / KT LTE`، و `TPEG`). احتفظ بنسخة الـ `Backup` اللي بنسحبها بالخطوة الثالثة عشان تقدر ترجع كوري `100%` بأي وقت لو بغيت.

---

## 2. الخطوة الأولى — فك تشفير فيرموير الشرق الأوسط وعمل الباتش على اللابتوب

1. ادخل مجلد التحديث الخليجي اللي حمّلته من برنامج هيونداي وحدد ملف `update_package.zip` (تلقاه داخل `2017_19_Azera_ME\STDGEN5\...\system\update_package.zip`).
2. فك تشفير الحزمة واستخرج ملفاتها بسكربت [`hyundai_crack.py`](../hyundai_crack.py):
</div>

```cmd
python hyundai_crack.py path\to\update_package.zip
:: تلميح: لإصدار IG.MES.SOP.V142.250616.STD_H تقدر تلصق المفاتيح الجاهزة فورا لما يسألك:
:: 7c629412 1b648727 7125c267
```

<div dir="rtl">

   بعد ما يخلص بتلقى الملفات مفكوكة داخل مجلد `update_extracted\` (`boot.img` و `recovery.img` و `system.ext4`).

3. **أهم خطوة بالشغل كله — سوّ الباتش لملف `system.ext4` لتعطيل `QuickBoot` (`ro.QB.enable=0`):**
   ملف `system.ext4` الخليجي الخام يجي من المصنع وفيه `ro.QB.enable=1`، وهذا يتعارض مع البوتلودر الكوري (`lk.rom`) ويدخّلك بـ `Bootloop` كل 3 دقايق. شغّل أداة [`patch_mes_system.py`](../patch_mes_system.py) على `Windows` مباشرة (ما تحتاج لا `Linux` ولا `WSL`):
</div>

```cmd
python patch_mes_system.py update_extracted\system.ext4 -o 07_system_MES_NO_QB.ext4
```

<div dir="rtl">

4. انسخ هذي **الـ 3 ملفات** وحطها بواجهة كرت الـ **`SD Card`** (`FAT32`) مباشرة:
   * `07_system_MES_NO_QB.ext4` (حجمه `452,984,832 bytes` — **الملف المعدّل اللي فيه `ro.QB.enable=0`**)
   * `boot.img` (حجمه `10,717,184 bytes` — من مجلد `MES update_extracted\`)
   * `recovery.img` (حجمه `12,068,864 bytes` — من مجلد `MES update_extracted\`)

---

## 3. الخطوة الثانية — الدخول لوضع المهندسين `Engineering Mode` وتفعيل `ADB` بالسيارة

ليش نستخدم `ADB`؟ لأن تطبيق التحديث بالشاشة (`HKMC_SwUpdate`) يفحص توقيع `RSA 2048-bit` ويفحص المنطقة والموديل (`hyundaiD_kr` مقابل `ig_me`) فيرفض التحديث الخليجي من الواجهة. عن طريق `ADB` مع أداة الروت المدمجة بالنظام الكوري نتجاوز فحص المنطقة بالكامل وبأمان.

### 3.1 طريقة فتح `Engineering Mode`
1. بشاشة السيارة ادخل: **Settings (설정) → General (일반) → SW Info / Update (SW 정보)**.
2. في نفس السطر اللي فيه زر **Update (업데이트)**: اضغط **5 ضغطات يسار** زر `Update`، وبعدها مباشرة **ضغطتين يمين** زر `Update` (خلال 10 ثواني).
3. دخل الرقم السري (`PIN`):
   * **`0567`** (لإصدارات 2025/2026 الحديثة مثل `V141` و `V142`)
   * **`2306`** (للإصدارات الأقدم مثل `V119`)

### 3.2 تفعيل `ADB` (عندك طريقتين)
* **الطريقة الأولى — من القائمة مباشرة (`Module Info` / `Wi-Fi ADB`):**
  * ادخل **Module Info → ADB Setting** وشغّل **`ADB USB`** (واشبك سلك الـ `USB` بين اللابتوب ومنفذ الميديا بالسيارة)، **أو** اشبك الشاشة واللابتوب على نفس شبكة الجوال وفعّل **`ADB TCP / Wi-Fi ADB`** واتصل بالأمر `adb connect <HEAD_UNIT_IP>:5555`.
* **الطريقة الثانية — عن طريق أوامر `Factory Test` (احتياطية):**
  * ادخل **Diagnosis → Factory Test** *(تأكد إنها `Factory Test` مهو `DTC`)*.
  * بالخانة الفاضية فوق زر **SEND**، اكتب هالأوامر الثلاثة **واحد ورى الثاني بالترتيب** (حروف كابيتال وبينهم مسافة وحدة):
    1. اكتب `0A 01` واضغط **SEND** *(يدخل بوضع المصنع)*
    2. امسحه واكتب `65 01` واضغط **SEND** *(يشغّل `USB Debugging / adbd` فوراً)*
    3. امسحه واكتب `0A 02` واضغط **SEND** *(يطلع من وضع المصنع ويبقى الـ `ADB` شغّال)*

افتح `CMD` أو `PowerShell` بلابتوبك وتأكد إن الشاشة شبكت:
</div>

```cmd
adb devices -l
```

<div dir="rtl">

لازم يطلع لك اسم الجهاز `daudioplus_hyundaiD_kr` (أو `daudioplus`) وجنبه كلمة `device`.

---

## 4. الخطوة الثالثة — أخذ صلاحية `Root` (`amossu`) وسحب `Backup` كامل للأقسام الكورية

ركّب كرت الـ `SD Card` بمدخل الكرت بالشاشة، وافتح `adb shell` وخذ صلاحية `root` عن طريق `/system/bin/amossu` (ملف `setuid-root` رسمي موجود من المصنع داخل النظام الكوري):
</div>

```sh
adb shell
/system/bin/amossu
id
# لازم يطلع لك: uid=0(root) gid=0(root)
```

<div dir="rtl">

### سحب النسخة الاحتياطية الإلزامية (`Backup`) قبل نكتب أي بايت
نفّذ الأوامر هذي وتأكد ما يطلع لك أي خطأ:
</div>

```sh
# تأكد أول من اسم مسار كرت الذاكرة الخارجية (غالباً /mnt/ext_sdcard أو /storage/sdcard1)
df | grep sdcard

mkdir -p /mnt/ext_sdcard/backup_kor

dd if=/dev/block/mmcblk0boot0               of=/mnt/ext_sdcard/backup_kor/boot0_lk.bin    bs=1M
dd if=/dev/block/platform/bdm/by-num/p1     of=/mnt/ext_sdcard/backup_kor/p1_boot.img     bs=4M
dd if=/dev/block/platform/bdm/by-num/p2     of=/mnt/ext_sdcard/backup_kor/p2_system.ext4  bs=4M
dd if=/dev/block/platform/bdm/by-num/p6     of=/mnt/ext_sdcard/backup_kor/p6_recovery.img bs=4M
dd if=/dev/block/platform/bdm/by-num/p8     of=/mnt/ext_sdcard/backup_kor/p8_misc.bin     bs=1M
sync
ls -la /mnt/ext_sdcard/backup_kor/
```

<div dir="rtl">

*(تأكد إن حجم `p2_system.ext4` طلع `452,984,832` بايت، وحجم كل واحد من `p1` و `p6` و `boot0` طلع `16,777,216` بايت. ويفضّل تنسخ مجلد `backup_kor` للابتوبك وتحتفظ فيه بأمان).*

---

## 5. الخطوة الرابعة — تفليش نظام الشرق الأوسط المعدّل (بدون `Bootloop`)

> **قواعد ذهبية انتبه لها قبل تنفّذ أوامر `dd`:**
> 1. **خلّ السيارة شغّالة** طول وقت التفليش عشان ما تطفي الشاشة أو ينزل جهد البطارية بنص الكتابة.
> 2. **لا تلمس `/dev/block/mmcblk0boot0` (`lk.rom`) نهائياً!** بقاء البوتلودر الكوري الأصلي بدون لمس يضمن لك **0% خطر موت الشاشة (`Hard Brick`)**.
> 3. **تأكد مليون بالمية إنك تفلّش الملف المعدّل `07_system_MES_NO_QB.ext4` (`ro.QB.enable=0`)** مهو ملف `system.ext4` الخام!
> 4. **لازم تفلّش `boot.img` (`p1`) مع `system` (`p2`)** — لأن `boot.img` الكوري يسوي `bind-mount` لمجلد `/part2/app` فوق `/system/app` ويخفي تطبيقات الشرق الأوسط لو ما حدّثت `p1`.

داخل جلسة `adb shell` (وأنت `uid=0(root)`) نفّذ هالأوامر بالترتيب:
</div>

```sh
# 1. كتابة نظام الشرق الأوسط المعدل (ro.QB.enable=0) على القسم p2
dd if=/mnt/ext_sdcard/07_system_MES_NO_QB.ext4 of=/dev/block/platform/bdm/by-num/p2 bs=4M
sync

# 2. كتابة الكيرنل/البوت الخليجي على القسم p1
dd if=/mnt/ext_sdcard/boot.img of=/dev/block/platform/bdm/by-num/p1 bs=4M
sync

# 3. كتابة الريكفري الخليجي على القسم p6
dd if=/mnt/ext_sdcard/recovery.img of=/dev/block/platform/bdm/by-num/p6 bs=4M
sync

# 4. تصفير قسم أوامر البوت p8 (misc) ومسح رأس قسم السبات p11 (qb_data)
dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p8  bs=64k count=1
dd if=/dev/zero of=/dev/block/platform/bdm/by-num/p11 bs=1M  count=4
sync

# 5. توجيه الريكفري لعمل Wipe Data / Factory Reset نظيف تلقائياً ثم إعادة التشغيل
echo "boot-recovery" > /dev/block/platform/bdm/by-num/p8
mkdir -p /cache/recovery
printf -- "--wipe_data\n--locale=ar_EG\n" > /cache/recovery/command
sync
reboot recovery
```

<div dir="rtl">

### وش بيصير الحين؟
1. بتعيد الشاشة تشغيلها وتدخل على **`MES Recovery`**، وبتسوي فورمات نظيف لقسم `/data` (`p3`) وقسم `/cache` (`p5`) عشان تمسح قواعد البيانات الكورية القديمة، وتنظّف `p8 (misc)` وتقلع على الأندرويد.
2. **أول إقلاع (`Cold Boot`) بياخذ من دقيقتين إلى 5 دقايق** على شعار `HYUNDAI` بينما يبني النظام ملفات التطبيقات لأول مرة (وبعدها في كل تشغيلة عادية للسيارة بتشتغل خلال ~20–25 ثانية).
3. بتفتح معك الشاشة مباشرة على **واجهة الشرق الأوسط العربية (`IGAS.S5AMC.ME`)** بثبات تام وصفر `Bootloop`!

---

## 6. الخطوة الخامسة — تشغيل خرائط الشرق الأوسط (والتحويل الرسمي الكامل عبر كرت الـ `SD Card`)

بما إن أقسام النظام الداخلية ما يجي داخلها ملفات الخرائط، أول ما تضغط زر **MAP / NAV** بتطلع لك رسالة طبيعية:
> `Navigation unavailable. Please update your system.`

عندك الحين **خيارين مجربين وناجحين** باستخدام كرت `SD Card` (`32 GB` مفرمت `FAT32`) مجهز من برنامج **Hyundai Navigation Updater** (`2017_19_Azera_ME`):

* **الخيار الأول (خرائط فقط — مع بقاء الإقلاع بدون `QuickBoot`):**
  1. انسخ مجلدات الخرائط (`LGENavi` / `ANC` وملفات الخرائط) لـ واجهة كرت الـ `SD Card` **واحذف مجلد `STDGEN5`** عشان ما يطلب تحديث.
  2. دخّل الكرت بالشاشة — **بتشتغل معك الخرائط والتوجيه الصوتي العربي فوراً!**

* **الخيار الثاني (المجرّب عملياً على السيارة — إكمال التحويل الرسمي 100% لـ `lk.rom` و `MICOM`):**
  1. انسخ حزمة **`2017_19_Azera_ME` كاملة** (شاملة مجلد `STDGEN5` + الخرائط) على كرت الـ `SD Card`.
  2. **والسيارة شغّالة** (لا تطفي السيارة أبد وقت التحديث!)، دخّل الكرت واضغط **تحديث (`Update`)** من شاشة السيارة.
  3. لأن شاشتك صارت تعرّف نفسها كـ `daudioplus_ig_me` وعليها **`MES recovery` (`p6`)**، بيقبل التحديث الرسمي ويمرّ فيه نظامياً، ويحدّث البوتلودر `lk.rom` (`write_bootloader`) والـ `MICOM` (`IG.MES.293...`) والنظام والـ `snapshot` مع تفعيل `QuickBoot` الأصلي بدون أي `Bootloop`!

---

## 7. التحديثات الرسمية بالمستقبل

* **إذا نفّذت الخيار الثاني فوق (التحديث الرسمي الكامل من الكرت):** مبروك — شاشتك صارت الحين **`100%` شرق أوسط أصلي** (بوتلودر `lk.rom` + `MICOM` + نظام + خرائط)، وتقدر مستقبلاً تركّب أي تحديث رسمي ينزله برنامج **Hyundai Navigation Updater** من زر `تحديث` بالشاشة بكل أمان!
* **إذا فضّلت البقاء على الخيار الأول (بدون تحديث البوتلودر):** تحديثات ملفات الخرائط (`LGENavi`) على الكرت آمنة `100%` بأي وقت.

</div>
