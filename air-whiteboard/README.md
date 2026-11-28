# Air Whiteboard

تخته سفید هوایی با نوک انگشت — نوشتن، پاک کردن، چند صفحه، ذخیره PNG باکیفیت.

<p align="center">
  <a href="#فارسی">فارسی</a> | <a href="#english">English</a>
</p>

---

## فارسی

### چه کار می‌کند؟

یک بوم Full HD باز می‌شود. با وب‌کم دست را می‌خواند و روی تخته می‌کشد:

| ابزار | ژست | ضخامت |
|---|---|---|
| قلم نازک | انگشت سبابه | ۶px |
| قلم متوسط | انگشت میانی | ۱۲px |
| قلم ضخیم | انگشت حلقه | ۱۸px |
| قلم خیلی ضخیم | انگشت کوچک | ۲۴px |
| پاک‌کن | شست (بقیه انگشت‌ها جمع) | ۲۸px+ |

رنگ قلم و رنگ تخته قابل تغییر است. چند صفحه می‌سازید و خروجی را PNG بدون افت کیفیت در `saves/` ذخیره می‌کنید.

### نصب و اجرا

```powershell
cd air-whiteboard
.\install.ps1
.\run.ps1
```

```bash
cd air-whiteboard
chmod +x install.sh run.sh
./install.sh
./run.sh
```

### کلیدها

- `S` ذخیره PNG باکیفیت
- `C` پاک کردن صفحه جاری
- `N` صفحه جدید
- `[` / `]` صفحه قبل / بعد
- `P` رنگ قلم
- `B` رنگ تخته
- `Q` / `ESC` خروج

### پیش‌نیاز

پایتون ۳.۱۰+، وب‌کم، ویندوز یا لینوکس.

---

## English

Finger-drawn air whiteboard with per-finger brush sizes, thumb eraser, multi-page canvas, pen/board colors, and lossless PNG export to `saves/`.

```powershell
cd air-whiteboard
.\install.ps1
.\run.ps1
```
