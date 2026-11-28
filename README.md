# Hand Mouse Camera

کنترل ماوس با وب‌کم و تشخیص دست. پروژه دو نسخهٔ جدا دارد؛ هر کدام پوشه، README، اسکریپت نصب، اجرا و ساخت خروجی خودش را دارد.

<p align="center">
  <a href="#فارسی">فارسی</a> | <a href="#english">English</a>
</p>

---

## فارسی

### نسخه‌ها

| پوشه | توضیح |
|---|---|
| [`one-hand/`](one-hand/) | کنترل ماوس با **یک دست** |
| [`two-hands/`](two-hands/) | کنترل ماوس با **دست راست** + میانبرها با **دست چپ** |

جزئیات کامل نحوه کار، ژست‌ها، حالت تست، نصب و ساخت خروجی را داخل README همان پوشه بخوانید:

- [README نسخه یک‌دست](one-hand/README.md)
- [README نسخه دو‌دست](two-hands/README.md)

### شروع سریع

**یک دست**

```powershell
cd one-hand
.\install.ps1
.\run.ps1
```

**دو دست**

```powershell
cd two-hands
.\install.ps1
.\run.ps1
```

روی لینوکس به‌جای `.ps1` از `install.sh` و `run.sh` استفاده کنید.

### ساخت خروجی

داخل هر پوشه:

```powershell
.\build_windows.ps1
```

```bash
./build_linux.sh
```

هر نسخه خروجی خودش را در `dist/` همان پوشه می‌سازد.

### ساختار پروژه

```text
hand-mouse-camera/
  README.md
  LICENSE
  one-hand/          # نسخه یک دست
  two-hands/         # نسخه دو دست
```

### مجوز

[MIT License](LICENSE)

---

## English

Webcam hand tracking to control the mouse. The repo has two separate apps; each folder has its own README, install/run/build scripts.

| Folder | Description |
|---|---|
| [`one-hand/`](one-hand/) | One-hand mouse control |
| [`two-hands/`](two-hands/) | Right hand = mouse, Left hand = shortcuts |

See each folder README for full gesture docs and build steps:

- [One-hand README](one-hand/README.md)
- [Two-hands README](two-hands/README.md)

### License

[MIT License](LICENSE)
