# Hand Mouse — One Hand

کنترل ماوس فقط با **یک دست** از طریق وب‌کم.

<p align="center">
  <a href="#فارسی">فارسی</a> | <a href="#english">English</a>
</p>

---

## فارسی

### این برنامه چه کار می‌کند؟

دوربین را روشن می‌کند، دست شما را با MediaPipe تشخیص می‌دهد، و موقعیت کف دست را به مختصات صفحه تبدیل می‌کند تا مکان‌نما حرکت کند. با نزدیک کردن انگشتان به شست یا جمع کردن انگشتان، کلیک، دوبل‌کلیک، کلیک راست، درگ و اسکرول انجام می‌شود.

تصویر دوربین به‌صورت آینه نشان داده می‌شود و کنار آن یک پنل راهنما قرار دارد. دو حالت دارید:

- **LIVE**: ژست‌ها واقعاً روی سیستم اجرا می‌شوند.
- **TEST**: ژست‌ها فقط تشخیص داده می‌شوند و در چک‌لیست تیک می‌خورند؛ روی ماوس و سیستم اثری ندارند.

### پیش‌نیاز

- ویندوز یا لینوکس (ترجیحاً X11)
- پایتون ۳.۱۰ یا جدیدتر
- وب‌کم

### نصب وابستگی‌ها (دانلود پکیج‌ها)

**ویندوز**

```powershell
cd one-hand
.\install.ps1
```

**لینوکس**

```bash
cd one-hand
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

خروجی: `dist\HandMouseOneHand\HandMouseOneHand.exe`

**لینوکس → باینری**

```bash
./build_linux.sh
```

خروجی: `dist/HandMouseOneHand/HandMouseOneHand`

### کلیدهای صفحه

| کلید | کار |
|---|---|
| `T` | سوییچ TEST / LIVE |
| `R` | ریست چک‌لیست تست (در حالت TEST) |
| `Q` یا `ESC` | خروج |

### نحوه کار ژست‌ها (متنی)

1. **حرکت مکان‌نما**  
   کف دست را داخل کادر خاکستری حرکت دهید. مرکز کف دست به مختصات صفحه نگاشت می‌شود و مکان‌نما نرم حرکت می‌کند.

2. **کلیک چپ**  
   نوک شست را به نوک انگشت اشاره نزدیک کنید (نیشگون کوتاه).

3. **دوبل‌کلیک**  
   نوک شست را به نوک انگشت میانه نزدیک کنید.

4. **کلیک راست**  
   نوک شست را به نوک انگشت حلقه نزدیک کنید.

5. **شروع درگ (کشیدن)**  
   حداقل سه انگشت را جمع کنید (حالت مشت نسبی). دکمه ماوس نگه داشته می‌شود.

6. **پایان درگ**  
   دست را دوباره کامل باز کنید تا دکمه ماوس رها شود.

7. **اسکرول**  
   انگشت اشاره و صورتی را بالا نگه دارید و میانه و حلقه را جمع کنید؛ بعد دست را بالا/پایین ببرید.

### حالت تست چطور کار می‌کند؟

1. `T` را بزنید تا وارد TEST شوید.
2. هر ژست را مقابل دوربین انجام دهید.
3. وقتی تشخیص داده شد، روی تصویر پیام می‌آید و در پنل کنار تصویر `[OK]` می‌شود.
4. در این حالت کلیک و اسکرول واقعی اجرا نمی‌شود؛ فقط تمرین تشخیص است.
5. با `R` چک‌لیست صفر می‌شود و با `T` به LIVE برمی‌گردید.

### ساختار این پوشه

```text
one-hand/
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

It opens the webcam, detects one hand with MediaPipe, maps palm position to screen coordinates, and moves the cursor. Finger pinches and fold patterns trigger click, double-click, right-click, drag, and scroll.

The camera view is mirrored. A side panel shows status and guides. Modes:

- **LIVE**: gestures control the real mouse
- **TEST**: gestures are detected and checked off only (no system actions)

### Install

```powershell
cd one-hand
.\install.ps1
```

```bash
cd one-hand
./install.sh
```

### Run

```powershell
.\run.ps1
```

```bash
./run.sh
```

### Build

```powershell
.\build_windows.ps1
```

```bash
./build_linux.sh
```

### Gestures

| Gesture | Action |
|---|---|
| Move palm | Move cursor |
| Thumb + Index | Left click |
| Thumb + Middle | Double click |
| Thumb + Ring | Right click |
| Fold 3+ fingers | Start drag |
| Open hand | End drag |
| Index + Pinky up | Scroll |
