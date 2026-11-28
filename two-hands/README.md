# Hand Mouse — Two Hands

کنترل ماوس و میانبرها با **دو دست** از طریق وب‌کم.

<p align="center">
  <a href="#فارسی">فارسی</a> | <a href="#english">English</a>
</p>

---

## فارسی

### این برنامه چه کار می‌کند؟

دوربین را روشن می‌کند و تا دو دست را هم‌زمان تشخیص می‌دهد.

- **دست راست**: کنترل ماوس (حرکت، کلیک، درگ، اسکرول)
- **دست چپ**: میانبرهای سیستم (کپی، پیست، برش، Undo، صدا، Alt+Tab، زوم، قفل ماوس، اسکرین‌شات)

چون تصویر آینه است، برچسب دست‌ها روی تصویر اصلاح می‌شود تا با دست واقعی شما جور باشد. کنار تصویر پنل راهنما هست و با کلید `N` بین راهنمای دست راست و چپ جابه‌جا می‌شوید.

دو حالت دارید:

- **LIVE**: ژست‌ها واقعاً اجرا می‌شوند.
- **TEST**: فقط تشخیص و تیک خوردن در چک‌لیست؛ بدون اثر روی سیستم.

### پیش‌نیاز

- ویندوز یا لینوکس (ترجیحاً X11)
- پایتون ۳.۱۰ یا جدیدتر
- وب‌کم
- بهتر است هر دو دست کامل داخل قاب دوربین باشند

### نصب وابستگی‌ها (دانلود پکیج‌ها)

**ویندوز**

```powershell
cd two-hands
.\install.ps1
```

**لینوکس**

```bash
cd two-hands
chmod +x install.sh run.sh build_linux.sh
./install.sh
```

### اجرا

**ویندوز**

```powershell
.\run.ps1
```

**لینوکس**

```bash
./run.sh
```

یا مستقیم:

```bash
python app.py
```

### ساخت خروجی (EXE / باینری)

**ویندوز → EXE**

```powershell
.\build_windows.ps1
```

خروجی: `dist\HandMouseTwoHands\HandMouseTwoHands.exe`

**لینوکس → باینری**

```bash
./build_linux.sh
```

خروجی: `dist/HandMouseTwoHands/HandMouseTwoHands`

### کلیدهای صفحه

| کلید | کار |
|---|---|
| `T` | سوییچ TEST / LIVE |
| `N` | صفحه بعدی راهنما / چک‌لیست تست |
| `R` | ریست چک‌لیست تست (در حالت TEST) |
| `Q` یا `ESC` | خروج |

### نحوه کار — دست راست (ماوس)

1. **حرکت مکان‌نما**  
   کف دست راست را داخل کادر حرکت دهید.

2. **کلیک چپ**  
   شست را به انگشت اشاره نزدیک کنید.

3. **دوبل‌کلیک**  
   شست را به انگشت میانه نزدیک کنید.

4. **کلیک راست**  
   شست را به انگشت حلقه نزدیک کنید.

5. **درگ**  
   حداقل سه انگشت را جمع کنید تا کشیدن شروع شود؛ با باز کردن دست تمام می‌شود.

6. **اسکرول**  
   اشاره و صورتی بالا، میانه و حلقه جمع؛ بعد حرکت عمودی دست.

### نحوه کار — دست چپ (میانبرها)

1. **کپی**  
   مشت کامل (چهار انگشت جمع) → `Ctrl+C`

2. **پیست**  
   شست نزدیک اشاره → `Ctrl+V`

3. **برش**  
   شست نزدیک میانه → `Ctrl+X`

4. **Undo**  
   علامت Victory (اشاره و میانه باز، بقیه جمع) → `Ctrl+Z`

5. **افزایش صدا**  
   فقط انگشت اشاره بالا باشد.

6. **کاهش صدا**  
   فقط انگشت صورتی بالا باشد.

7. **تعویض پنجره**  
   اشاره و صورتی بالا، میانه و حلقه جمع → `Alt+Tab`

8. **زوم**  
   سه انگشت اشاره/میانه/حلقه باز و صورتی جمع؛ حرکت عمودی دست → `Ctrl +` / `Ctrl -`

9. **قفل / باز کردن ماوس**  
   شست نزدیک حلقه. وقتی قفل باشد دست راست ماوس را تکان نمی‌دهد.

10. **اسکرین‌شات**  
    شست نزدیک صورتی. در ویندوز `Win+PrintScreen`؛ در لینوکس فایل PNG در پوشه کاربر ذخیره می‌شود.

### حالت تست چطور کار می‌کند؟

1. `T` را بزنید تا وارد TEST شوید.
2. با `N` بین چک‌لیست دست راست و دست چپ جابه‌جا شوید.
3. هر ژست را انجام دهید تا `[OK]` شود و پیام روی تصویر بیاید.
4. در TEST هیچ کلیک و میانبری روی سیستم اجرا نمی‌شود.
5. `R` چک‌لیست را صفر می‌کند؛ `T` شما را به LIVE برمی‌گرداند.

### نکته‌های کاربردی

- اول در TEST تمرین کنید، بعد LIVE را روشن کنید.
- نور یکنواخت و پس‌زمینه ساده دقت تشخیص را بهتر می‌کند.
- اگر دست چپ و راست جابه‌جا حس شد، هر دو دست را کامل داخل قاب بیاورید و کمی صبر کنید تا tracker پایدار شود.
- روی لینوکس، کنترل ماوس روی X11 پایدارتر از Wayland است.

### ساختار این پوشه

```text
two-hands/
  app.py                 برنامه اصلی
  requirements.txt       وابستگی اجرا
  requirements-build.txt وابستگی ساخت خروجی
  install.ps1 / install.sh
  run.ps1 / run.sh
  build_windows.ps1
  build_linux.sh
  README.md
```

---

## English

### What this app does

Detects up to two hands at once:

- **Right hand**: mouse control
- **Left hand**: system shortcuts

### Install / Run / Build

```powershell
cd two-hands
.\install.ps1
.\run.ps1
.\build_windows.ps1
```

```bash
cd two-hands
./install.sh
./run.sh
./build_linux.sh
```

### Right hand

| Gesture | Action |
|---|---|
| Move palm | Move cursor |
| Thumb + Index | Left click |
| Thumb + Middle | Double click |
| Thumb + Ring | Right click |
| Fist 3+ | Drag |
| Index + Pinky | Scroll |

### Left hand

| Gesture | Action |
|---|---|
| Fist | Copy |
| Thumb + Index | Paste |
| Thumb + Middle | Cut |
| Victory | Undo |
| Index only | Volume up |
| Pinky only | Volume down |
| Index + Pinky | Alt+Tab |
| 3 fingers move | Zoom |
| Thumb + Ring | Lock mouse |
| Thumb + Pinky | Screenshot |
