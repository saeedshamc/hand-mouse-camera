# Hand Mouse Camera

<p align="center">
  <a href="#english">English</a> | <a href="#فارسی">فارسی</a>
</p>

> **[English](#english) | [فارسی](#فارسی)**

## English

**Hand Mouse Camera** is a Windows Python application that uses a webcam and MediaPipe hand tracking to control the mouse with hand gestures.

### Features

- Move the cursor using the palm position
- Smooth cursor movement
- Single, double, and right-click gestures
- Drag-and-drop support
- Vertical scrolling
- Multi-monitor and virtual-desktop coordinate support
- Live mirrored camera preview
- Side panel with English and Persian gesture instructions
- Real-time status for scrolling, dragging, and clicking

### Requirements

- Windows
- Python 3.10 or later
- A webcam
- Camera permission for the Python process

### Installation

```powershell
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

To deactivate the virtual environment when finished:

```powershell
deactivate
```

The `.venv` directory is local only and is excluded from Git by `.gitignore`.

### Usage

```powershell
python app.py
```

Keep a hand visible to the camera and use the following gestures:

| Gesture | Action |
|---|---|
| Move the palm | Move the cursor |
| Bring the thumb close to the index finger | Left click |
| Bring the thumb close to the middle finger | Double click |
| Bring the thumb close to the ring finger | Right click |
| Fold three or more fingers | Start drag |
| Open the hand again | End drag |
| Index and pinky raised, middle and ring fingers folded | Scroll by moving the hand vertically |

Press `Ctrl+C` in the terminal to stop the application.

### Troubleshooting

- If the camera is not detected, close applications that may already be using it and run the script again.
- Use the webcam in a bright, evenly lit area for more reliable hand tracking.
- Keep the entire hand visible inside the camera frame.
- If MediaPipe installation fails, confirm that you are using a supported Python version and that `pip` is up to date.

### Project Structure

```text
app.py           # Main application
requirements.txt # Python dependencies
.gitignore       # Local and generated files excluded from Git
LICENSE          # MIT License
README.md        # English and Persian documentation
```

### License

This project is licensed under the [MIT License](LICENSE).

---

## فارسی

**Hand Mouse Camera** یک برنامهٔ پایتونی برای ویندوز است که با استفاده از وب‌کم و MediaPipe دست‌گیری اشاره‌های دست را تشخیص می‌دهد و ماوس را کنترل می‌کند.

### قابلیت‌ها

- حرکت مکان‌نما با موقعیت کف دست
- حرکت نرم و هموار مکان‌نما
- کلیک چپ، کلیک دوبل و کلیک راست
- پشتیبانی از Drag and Drop
- اسکرول عمودی
- پشتیبانی از مختصات چند مانیتوره و دسکتاپ مجازی

### پیش‌نیازها

- ویندوز
- پایتون نسخهٔ 3.10 یا جدیدتر
- وب‌کم
- مجوز دسترسی دوربین برای پردازش پایتون

### نصب

```powershell
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

اگر پاورشل از فعال‌سازی محیط مجازی جلوگیری کرد، اجرا کنید:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

پس از پایان کار، محیط مجازی را این‌گونه غیرفعال کنید:

```powershell
deactivate
```

پوشهٔ `.venv` محیطی محلی است و توسط `.gitignore` از Git کنار گذاشته می‌شود.

### اجرا

```powershell
python app.py
```

دست خود را مقابل دوربین نگه دارید و از اشاره‌های زیر استفاده کنید:

| اشارهٔ دست | عملکرد |
|---|---|
| حرکت دادن کف دست | حرکت مکان‌نما |
| نزدیک کردن انگشت شست به انگشت اشاره | کلیک چپ |
| نزدیک کردن انگشت شست به انگشت میانه | کلیک دوبل |
| نزدیک کردن انگشت شست به انگشت حلقه | کلیک راست |
| جمع کردن سه انگشت یا بیشتر | شروع کشیدن و رها کردن |
| باز کردن دوبارهٔ دست | پایان کشیدن |
| بالا نگه‌داشتن اشاره و صورتی و جمع کردن میانه و حلقه | اسکرول عمودی با حرکت دست |

برای توقف برنامه، در ترمینال `Ctrl+C` را فشار دهید.

### رفع مشکلات

- اگر دوربین شناسایی نشد، برنامه‌هایی را که از دوربین استفاده می‌کنند ببندید و اسکریپت را دوباره اجرا کنید.
- برای تشخیص بهتر دست، از نور مناسب و یکنواخت استفاده کنید.
- تمام دست را در قاب دوربین نگه دارید.
- اگر نصب MediaPipe شکست خورد، مطمئن شوید از نسخهٔ پایتون پشتیبانی‌شده استفاده می‌کنید و `pip` به‌روز است.

### ساختار پروژه

```text
app.py           # برنامهٔ اصلی
requirements.txt # وابستگی‌های پایتون
LICENSE          # مجوز MIT
README.md        # مستندات انگلیسی و فارسی
```

### مجوز

این پروژه تحت [مجوز MIT](LICENSE) منتشر شده است.
