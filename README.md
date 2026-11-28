# Hand Mouse Camera

<p align="center">
  <a href="#english">English</a> | <a href="#فارسی">فارسی</a>
</p>

## English

Control the mouse with webcam hand tracking. Two apps are included:

| App | File | Description |
|---|---|---|
| One hand | `app.py` | Cursor, click, drag, scroll |
| Two hands | `app_two_hands.py` | Right hand = mouse, Left hand = shortcuts |

### Features

- Live mirrored camera preview
- Clean bilingual side panel (EN / FA)
- **Test mode** to practice gestures safely (no real mouse/system actions)
- Smooth cursor movement
- Windows EXE and Linux binary build scripts

### Requirements

- Windows 10/11 or Linux (X11 desktop recommended)
- Python 3.10+
- Webcam
- Camera permission for the process

### Installation

**Windows (PowerShell)**

```powershell
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Linux**

```bash
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Usage

```bash
# One hand
python app.py

# Two hands
python app_two_hands.py
```

#### Keyboard shortcuts (both apps)

| Key | Action |
|---|---|
| `T` | Toggle **TEST** / **LIVE** mode |
| `N` | Next guide/test page (two-hand app) |
| `R` | Reset test checklist (in TEST mode) |
| `Q` / `ESC` | Exit |

#### Test mode

1. Press `T` to enter **TEST** mode.
2. Perform each gesture in front of the camera.
3. When a gesture is recognized, it appears on screen and gets checked `[OK]` in the panel.
4. In TEST mode, actions are **detected only** — mouse clicks and shortcuts are not executed.
5. Press `T` again to return to **LIVE** mode.

### One-hand gestures (`app.py`)

| Gesture | Action |
|---|---|
| Move palm | Move cursor |
| Thumb + Index | Left click |
| Thumb + Middle | Double click |
| Thumb + Ring | Right click |
| Fold 3+ fingers | Start drag |
| Open hand | End drag |
| Index + Pinky up | Scroll |

### Two-hand gestures (`app_two_hands.py`)

**Right hand — mouse**

| Gesture | Action |
|---|---|
| Move palm | Move cursor |
| Thumb + Index | Left click |
| Thumb + Middle | Double click |
| Thumb + Ring | Right click |
| Fist 3+ | Drag |
| Index + Pinky | Scroll |

**Left hand — shortcuts**

| Gesture | Action |
|---|---|
| Fist | Copy |
| Thumb + Index | Paste |
| Thumb + Middle | Cut |
| Victory (Index + Middle) | Undo |
| Index only | Volume up |
| Pinky only | Volume down |
| Index + Pinky | Alt+Tab |
| 3 fingers vertical move | Zoom in/out |
| Thumb + Ring | Lock / unlock mouse |
| Thumb + Pinky | Screenshot |

### Build EXE / binaries

Install build dependencies:

```bash
pip install -r requirements-build.txt
```

**Windows EXE**

```powershell
.\build_windows.ps1
```

Outputs:

- `dist\HandMouse\HandMouse.exe`
- `dist\HandMouseTwoHands\HandMouseTwoHands.exe`

**Linux binary**

```bash
chmod +x build_linux.sh
./build_linux.sh
```

Outputs:

- `dist/HandMouse/HandMouse`
- `dist/HandMouseTwoHands/HandMouseTwoHands`

> Build on the same OS you want to run on. A Windows EXE will not run on Linux and vice versa.

### Troubleshooting

- Close other apps using the webcam if the camera fails to open.
- Use even lighting and keep the full hand inside the frame.
- On Linux, prefer X11; Wayland may limit mouse automation.
- If MediaPipe install fails, confirm Python 3.10+ and an updated `pip`.

### Project structure

```text
app.py                 # One-hand app + test mode
app_two_hands.py       # Two-hand app + test mode
requirements.txt       # Runtime dependencies
requirements-build.txt # PyInstaller build dependencies
build_windows.ps1      # Windows EXE builder
build_linux.sh         # Linux binary builder
README.md
LICENSE
```

### License

MIT — see [LICENSE](LICENSE).

---

## فارسی

کنترل ماوس با وب‌کم و تشخیص دست. دو برنامه جدا دارید:

| برنامه | فایل | توضیح |
|---|---|---|
| یک دست | `app.py` | حرکت، کلیک، درگ، اسکرول |
| دو دست | `app_two_hands.py` | دست راست = ماوس، دست چپ = میانبرها |

### قابلیت‌ها

- پیش‌نمایش زنده و آینه‌ای دوربین
- پنل راهنمای دو زبانه و تمیز
- **حالت تست** برای تمرین ژست‌ها بدون اجرای واقعی روی سیستم
- حرکت نرم مکان‌نما
- اسکریپت ساخت EXE ویندوز و باینری لینوکس

### نصب

**ویندوز**

```powershell
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**لینوکس**

```bash
git clone https://github.com/saeedshamc/hand-mouse-camera.git
cd hand-mouse-camera
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### اجرا

```bash
python app.py
python app_two_hands.py
```

#### کلیدها

| کلید | کار |
|---|---|
| `T` | سوییچ بین حالت **TEST** و **LIVE** |
| `N` | صفحه بعدی راهنما/تست (نسخه دو دست) |
| `R` | ریست چک‌لیست تست |
| `Q` / `ESC` | خروج |

#### حالت تست

1. کلید `T` را بزنید تا وارد **TEST** شوید.
2. هر ژست را مقابل دوربین انجام دهید.
3. وقتی تشخیص داده شد، روی تصویر نمایش داده می‌شود و در پنل `[OK]` می‌خورد.
4. در حالت تست، کلیک و میانبرها **اجرا نمی‌شوند**؛ فقط تشخیص تمرین می‌شود.
5. دوباره `T` را بزنید تا به حالت **LIVE** برگردید.

### ساخت خروجی ویندوز / لینوکس

```bash
pip install -r requirements-build.txt
```

ویندوز:

```powershell
.\build_windows.ps1
```

لینوکس:

```bash
chmod +x build_linux.sh
./build_linux.sh
```

خروجی‌ها داخل پوشه `dist` ساخته می‌شوند. هر باینری را روی همان سیستم‌عاملی بسازید که می‌خواهید اجرا کنید.

### مجوز

این پروژه تحت [مجوز MIT](LICENSE) منتشر شده است.
