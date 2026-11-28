# Hand Mouse Camera

مجموعه‌ای از اپ‌های کنترل با وب‌کم و تشخیص دست. هر اپ پوشه، README و اسکریپت نصب/اجرای خودش را دارد.

<p align="center">
  <a href="#فارسی">فارسی</a> | <a href="#english">English</a>
</p>

---

## فارسی

### اپ‌ها

| پوشه | توضیح |
|---|---|
| [`one-hand/`](one-hand/) | کنترل ماوس با **یک دست** |
| [`two-hands/`](two-hands/) | ماوس با **دست راست** + میانبر با **دست چپ** |
| [`air-whiteboard/`](air-whiteboard/) | **تخته سفید هوایی** — نوشتن با انگشت، پاک‌کن شست، چند صفحه، PNG |
| [`vision-windows/`](vision-windows/) | کنترل پنجره مثل VisionOS — جابه‌جایی / ریسایز / دسکتاپ |
| [`accessibility-mouse/`](accessibility-mouse/) | موس آهسته + کلیک نگه‌داشتن + ذره‌بین |

جزئیات هر اپ را داخل README همان پوشه بخوانید.

### شروع سریع

```powershell
cd air-whiteboard   # یا one-hand / two-hands / vision-windows / accessibility-mouse
.\install.ps1
.\run.ps1
```

روی لینوکس: `install.sh` و `run.sh` (به‌جز `vision-windows` که فعلاً ویندوز است).

### ساختار

```text
hand-mouse-camera/
  one-hand/
  two-hands/
  air-whiteboard/
  vision-windows/
  accessibility-mouse/
  README.md
  LICENSE
```

### مجوز

[MIT License](LICENSE)

---

## English

A set of webcam hand-tracking apps. Each app lives in its own folder with README + install/run scripts.

| Folder | Description |
|---|---|
| [`one-hand/`](one-hand/) | One-hand mouse |
| [`two-hands/`](two-hands/) | Right = mouse, Left = shortcuts |
| [`air-whiteboard/`](air-whiteboard/) | Finger whiteboard, eraser, pages, PNG |
| [`vision-windows/`](vision-windows/) | Move / resize windows + virtual desktops |
| [`accessibility-mouse/`](accessibility-mouse/) | Slow mouse, dwell-click, magnifier |

### License

[MIT License](LICENSE)
