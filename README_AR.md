<div align="center">

**🌐 Language / اللغة:** **[English](README.md)** | **العربية 🇸🇦**

</div>

<div dir="rtl">

---

# أدوات فك التشفير وتعريب شاشات Hyundai iGAS (Gen5) — `KOR → MES`

أدوات وشروحات مجرّبة ومفحوصة خطوة بخطوة لفك تشفير تحديثات شاشات **Hyundai Mobis Standard Gen5 (`iGAS` / `Telechips TCC8931`)**، وتحويل شاشات **Hyundai Grandeur IG (2018–2019)** الوارد الكوري (`KOR`) إلى **نظام الشرق الأوسط (`MES`) الكامل (قوائم وكيبورد عربي/إنجليزي + ترددات راديو الخليج + خرائط الشرق الأوسط الرسمية)** برمجياً وأنت جالس بالسيارة بدون فك مسمار واحد، مع قسم طوارئ منفصل للي تورّط سابقاً بـ `Bootloop`.

---

## اختر مسارك حسب وضع شاشتك

| وضع الشاشة عندك حالياً | الشرح اللي تمشي عليه | وش تحتاج من قطع؟ |
| :--- | :--- | :--- |
| **شاشتك الكورية (`KOR`) شغّالة طبيعي** *(تبي تعرّبها وتحوّلها خليجي بأمان)* | **[`docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md`](docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md)** *([English](docs/KOR_TO_MES_CONVERSION_GUIDE.md))* | **برمجياً بس!** لابتوب + سلك `USB` (أو `Wi-Fi`) + كرت `SD Card` *(لا فك ديكور، ولا مبرمجة `eMMC`، ولا `Bootloop` نهائياً)* |
| **الشاشة معلّقة بـ `Bootloop` كل 3 دقايق** *(تطلع لك شاشة `Preparing Quick Boot Image` وتطفي)* | **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md)** *([English](docs/BOOTLOOP_EMMC_ISP_UNBRICK.md))* | قسم الطوارئ والإنقاذ عبر **`1-Bit eMMC ISP`** (`XGecu T48` + `EMMC_ISP Adapter`) |

---

## وش الموجود بالمستودع؟

| الملف | وظيفته |
| :--- | :--- |
| [`hyundai_gui.py`](hyundai_gui.py) / [`START_GUI.bat`](START_GUI.bat) | **الواجهة الرسومية السهلة للمبتدئين (`عربي / English`):** دبل كليك على `START_GUI.bat` وتفتح لك نافذة خطوة بخطوة تفك الملفات وتعطّل `QuickBoot` وتشبك `ADB` وتاخذ `Backup` إلزامي وتفلّش `Grandeur IG` و `Santa Fe TM` بدون كتابة أمر واحد! |
| [`hyundai_crack.py`](hyundai_crack.py) | أداة فك تشفير `ZipCrypto` لحزم التحديث الرسمية (`update_package.zip`) عن طريق `bkcrack`، واستخراج `update.zip` و `otacerts.zip`، وحساب باسورد `SHA-512` المزدوج من قيم `build.prop`. |
| [`patch_mes_system.py`](patch_mes_system.py) | **أداة تعديل النظام (`No-QuickBoot Patcher`):** تعدّل ملف `system.ext4` الخليجي وتقفل `QuickBoot` (`ro.QB.enable=1` ⬅️ `ro.QB.enable=0`) مباشرة على `Windows` بضغطة زر عشان يشتغل على البوتلودر الكوري بدون أي `Bootloop`. |
| [`docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md`](docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md) | **الدليل الكامل للتعريب والتحويل (`KOR → MES`):** فك التشفير، عمل الباتش لـ `system.ext4`، الدخول لـ `Engineering Mode`، تفعيل `ADB`، أخذ صلاحية الروت عبر `/system/bin/amossu`، سحب `Backup`، التفليش بأوامر `dd`، وتشغيل خرائط الخليج على `SD Card`. |
| [`FIRMWARE_ANALYSIS_AR.md`](FIRMWARE_ANALYSIS_AR.md) | تقرير التحليل الهندسي العكسي لحزم `STDGEN5`، وملفات `onebin/`، وبوابتي التوقيع `RSA`، وبنية البوتلودر `lk.rom` *([English](FIRMWARE_ANALYSIS.md))*. |
| [`igas_emmc_isp_tool.py`](igas_emmc_isp_tool.py) | *(لقسم طوارئ الـ `eMMC ISP` بس)* يفحص ملف `UserData.BIN` وجداول `MBR + Extended EBR`، ويكشف أمر الريكفري العالق في `p8 (misc)`، ويستخرج `lk.rom` من `BOOT1.BIN`، ويبني ملفات التفليش المحاذاة لـ `64 KB` لبرنامج `Xgpro`. |
| [`docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md) | *(لقسم طوارئ الـ `eMMC ISP` بس)* شرح الإنقاذ ونقاط اللحام الـ 6 المفحوصة على بوردة `D_AUDIO+ MAIN_DUAL` (`M3042001513`) للي شاشته طاحت بـ `Bootloop` وفقد اتصال `ADB`. |

---

## ملخص سريع لخطوات التعريب الآمن (بدون فك الشاشة)

دام شاشتك الكورية شغّالة طبيعي، **مستحيل تدخل `Bootloop` ولا أنت بحاجة مبرمجة `eMMC` أبداً** إذا مشيت على هالخطوتين:

### 1. فك التشفير وسوّ الباتش لملف الشرق الأوسط (`2017_19_Azera_ME`) على لابتوبك
</div>

```cmd
:: 1. فك تشفير update_package.zip (باستخدام bkcrack + 7-Zip)
python hyundai_crack.py update_package.zip

:: 2. تعطيل QuickBoot (ro.QB.enable=0) داخل ملف system.ext4 المستخرج
python patch_mes_system.py update_extracted\system.ext4 -o 07_system_MES_NO_QB.ext4
```

<div dir="rtl">

### 2. فعّل `ADB` وفلّش عن طريق الروت المدمج (`amossu`)
1. من الشاشة ادخل: **Settings → General → SW Info** ⬅️ اضغط **5 ضغطات يسار** زر `Update`، وبعدها **ضغطتين يمين** زر `Update` ⬅️ وحط الرقم السري **`0567`** (أو `2306`).
2. فعّل **`ADB USB`** (من `Module Info → ADB Setting`، أو من `Diagnosis → Factory Test` بإرسال `0A 01` ثم `65 01` ثم `0A 02`) أو فعّل **`Wi-Fi ADB`**.
3. افتح `adb shell`، وخذ صلاحية `root` بالأمر المدمج `/system/bin/amossu`، واسحب `Backup` كامل لأقسامك الكورية على `SD Card`، وبعدها فلّش **`07_system_MES_NO_QB.ext4` (`p2`) + `boot.img` (`p1`) + `recovery.img` (`p6`)** (بدون ما تلمس `mmcblk0boot0` / `lk.rom` نهائياً!)، وامسح الداتا وركّب كرت خرائط الخليج.

👉 **امش على الأوامر بالتفصيل سطر بسطر في: [`docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md`](docs/KOR_TO_MES_CONVERSION_GUIDE_AR.md).**

---

## مفاتيح وباسوردات الفيرموير المعروفة (`hyundai_crack.py`)

| الإصدار (`Firmware`) | تاريخ الحزمة | مفاتيح `ZipCrypto` (`bkcrack`) | باسورد الأرشيف (`ZIP Password`) |
| :--- | :--- | :--- | :--- |
| `V119 KOR` | 31 Jul 2020 | `9932e869 a3deb24d c6838559` | — |
| `V142 MES` (`IG.MES.SOP.V142.250616.STD_H`) | 16 Jun 2025 | `7c629412 1b648727 7125c267` | `9659752E23D1D9982B8B9A642CC9` |
| `V141 KOR` (`HYUNDAID.KOR.SOP.V141.260114.STD_H`) | 14 Jan 2026 | `43043bc0 37d3884a ef0cc88c` | `DE4453F2728293C3A5B3026051FB` |
| `V142 MES Santa Fe TM` (`TM.MES.SOP.V142.250616.STD_M`) | 16 Jun 2025 | `bb080e45 9677d5a1 62564090` | `AFB2A4D25F0D6EEA1C366DA78594` |
| `V141 KOR Santa Fe TM` (`HYUNDAIC.KOR.SOP.V141.260114`) | 14 Jan 2026 | `289c1a5b b80dd2aa 46eb1d47` | `0CD4D3FBF9AD40E3FBFD7B1437CB` |

---

## قسم الطوارئ المستقل (للي علق في `Bootloop` بس)

إذا أحد فلّش قبل كذا ملف `system.ext4` خام بدون باتش (`ro.QB.enable=1`) وعلقت معه الشاشة تعيد التشغيل كل 3 دقايق وانقطع عليه الـ `ADB`:
- راجع دليل الإنقاذ الهاردويري المفصول بالكامل في **[`docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md`](docs/BOOTLOOP_EMMC_ISP_UNBRICK_AR.md)** مع أداة **[`igas_emmc_isp_tool.py`](igas_emmc_isp_tool.py)**.

---

## السيارات المدعومة
- **Hyundai Grandeur IG (2018–2019) / Hyundai Azera** — شاشات Mobis Standard Gen5 (`iGAS` / `IGAH`, معالج `Telechips TCC8931`, نظام `Android 4.2.2`).
- **Hyundai Santa Fe TM (2018–2020)** — شاشات Mobis Standard Gen5 (`DAUDIO+_M`, `HYUNDAIC.KOR` / `TM.MES`, نظام `Android 4.2.2`). *(تم التحقق إن بوتلودر `KOR lk.rom` للسنتافي برضه ما فيه محرك `QuickBoot`، يعني باتش `ro.QB.enable=0` ضروري له تماماً!)*

## المراجع
- [Hyundai Head Unit ZipCrypto Research — xakcop](https://xakcop.com/post/hyundai-hack/)
- [How I Hacked my Car — Programming With Style](https://programmingwithstyle.com/posts/howihackedmycarpart5/)
- [bkcrack — ZipCrypto known-plaintext attack](https://github.com/kimci86/bkcrack)

## إخلاء مسؤولية
هذا المشروع للأغراض التعليمية والبحثية والاستخدام الشخصي على سيارتك الخاصة. احرص دايم تاخذ `Backup` كامل وتتحقق من حجم الملفات قبل أي كتابة على الذاكرة.

</div>
