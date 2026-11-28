import cv2
import mediapipe as mp
import math
import time
import os
import platform
import sys
from datetime import datetime
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display


# ضخامت هر انگشت (پیکسل روی بوم باکیفیت)
FINGER_RADIUS = {
    "thumb": 28,   # پاک‌کن
    "index": 6,    # قلم نازک
    "middle": 12,
    "ring": 18,
    "pinky": 24,
}

PEN_COLORS = [
    (30, 30, 30),       # مشکی
    (220, 50, 50),      # قرمز
    (40, 120, 220),     # آبی
    (40, 170, 80),      # سبز
    (240, 160, 30),     # نارنجی
    (150, 70, 200),     # بنفش
    (255, 255, 255),    # سفید
]

BOARD_COLORS = [
    (248, 248, 245),    # سفید گرم
    (236, 240, 245),    # خاکستری روشن
    (20, 24, 32),       # تیره
    (255, 250, 230),    # کرم
]


class AirWhiteboard:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            model_complexity=1,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.55,
        )

        # بوم باکیفیت (Full HD+)
        self.canvas_w = 1920
        self.canvas_h = 1080
        self.pages = []
        self.page_i = 0
        self.pen_color_i = 0
        self.board_color_i = 0
        self._new_page()

        self.prev_draw = None
        self.tool = "pen"  # pen | eraser
        self.active_finger = "index"
        self.status = "Ready"
        self.feedback = ""
        self.feedback_until = 0

        self.cam_w, self.cam_h = 640, 480
        self.preview_w = 320
        self.process_scale = 0.9
        self._font_cache = {}
        self._frame_i = 0

        self.window_name = "Air Whiteboard"
        self.ui_w = 280
        self.smooth_x = deque(maxlen=4)
        self.smooth_y = deque(maxlen=4)

        self.save_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves")
        os.makedirs(self.save_dir, exist_ok=True)

        if platform.system() == "Windows":
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(0)
        else:
            self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cam_w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cam_h)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        try:
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

        self._window_ready = False

    def _new_page(self):
        board = BOARD_COLORS[self.board_color_i]
        page = np.full((self.canvas_h, self.canvas_w, 3), board, dtype=np.uint8)
        self.pages.append(page)
        self.page_i = len(self.pages) - 1
        self.prev_draw = None

    @property
    def canvas(self):
        return self.pages[self.page_i]

    def persian(self, text):
        return get_display(arabic_reshaper.reshape(text))

    def get_font(self, size):
        cached = self._font_cache.get(size)
        if cached is not None:
            return cached
        paths = [
            r"C:\Windows\Fonts\tahoma.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        font = ImageFont.load_default()
        for path in paths:
            if os.path.exists(path):
                font = ImageFont.truetype(path, size)
                break
        self._font_cache[size] = font
        return font

    def finger_folded(self, hand, tip_id, pip_id):
        wrist = hand.landmark[0]
        tip = hand.landmark[tip_id]
        pip = hand.landmark[pip_id]
        return math.hypot(tip.x - wrist.x, tip.y - wrist.y) < math.hypot(
            pip.x - wrist.x, pip.y - wrist.y
        )

    def pick_active_tool(self, hand):
        """
        شست باز + بقیه جمع ≈ پاک‌کن
        هر انگشت باز دیگر = قلم با قطر مخصوص خودش
        اولویت با دورترین نوک از مچ بین انگشت‌های باز
        """
        states = {
            "thumb": not self.finger_folded(hand, 4, 3),
            "index": not self.finger_folded(hand, 8, 6),
            "middle": not self.finger_folded(hand, 12, 10),
            "ring": not self.finger_folded(hand, 16, 14),
            "pinky": not self.finger_folded(hand, 20, 18),
        }
        tip_ids = {"thumb": 4, "index": 8, "middle": 12, "ring": 16, "pinky": 20}
        wrist = hand.landmark[0]

        # حالت پاک‌کن: شست باز و حداقل ۳ انگشت دیگر جمع
        other_open = sum(1 for k, v in states.items() if k != "thumb" and v)
        if states["thumb"] and other_open <= 1:
            tip = hand.landmark[4]
            return "eraser", "thumb", tip.x, tip.y

        # بین انگشت‌های باز (غیرشست) دورترین از مچ را قلم کن
        best = None
        best_dist = -1
        for name in ("index", "middle", "ring", "pinky"):
            if not states[name]:
                continue
            tip = hand.landmark[tip_ids[name]]
            dist = math.hypot(tip.x - wrist.x, tip.y - wrist.y)
            if dist > best_dist:
                best_dist = dist
                best = (name, tip.x, tip.y)

        if best is None:
            # اگر چیزی باز نبود ولی شست باز است → پاک‌کن
            if states["thumb"]:
                tip = hand.landmark[4]
                return "eraser", "thumb", tip.x, tip.y
            return None, None, None, None

        name, x, y = best
        return "pen", name, x, y

    def cam_to_canvas(self, nx, ny):
        # حاشیه امن تا لبه دوربین به لبه بوم نچسبد
        margin = 0.08
        x = (nx - margin) / max(1e-6, 1.0 - 2 * margin)
        y = (ny - margin) / max(1e-6, 1.0 - 2 * margin)
        x = 0.0 if x < 0 else 1.0 if x > 1 else x
        y = 0.0 if y < 0 else 1.0 if y > 1 else y
        return int(x * (self.canvas_w - 1)), int(y * (self.canvas_h - 1))

    def smooth_point(self, x, y):
        self.smooth_x.append(x)
        self.smooth_y.append(y)
        return int(sum(self.smooth_x) / len(self.smooth_x)), int(
            sum(self.smooth_y) / len(self.smooth_y)
        )

    def draw_stroke(self, x1, y1, x2, y2, tool, finger):
        radius = FINGER_RADIUS.get(finger, 8)
        if tool == "eraser":
            color = BOARD_COLORS[self.board_color_i]
            radius = max(radius, 26)
        else:
            color = PEN_COLORS[self.pen_color_i]
        cv2.line(self.canvas, (x1, y1), (x2, y2), color, radius * 2, lineType=cv2.LINE_AA)
        cv2.circle(self.canvas, (x2, y2), radius, color, -1, lineType=cv2.LINE_AA)

    def clear_page(self):
        self.pages[self.page_i] = np.full(
            (self.canvas_h, self.canvas_w, 3), BOARD_COLORS[self.board_color_i], dtype=np.uint8
        )
        self.prev_draw = None
        self.flash("Page cleared")

    def recolor_board(self):
        # فقط پیکسل‌های نزدیک رنگ قبلی بوم را عوض کن (خطوط بمانند تقریبی)
        old = BOARD_COLORS[(self.board_color_i - 1) % len(BOARD_COLORS)]
        new = BOARD_COLORS[self.board_color_i]
        page = self.canvas
        diff = np.abs(page.astype(np.int16) - np.array(old, dtype=np.int16))
        mask = np.all(diff < 18, axis=2)
        page[mask] = new

    def save_png(self):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = os.path.join(self.save_dir, f"whiteboard_p{self.page_i + 1}_{stamp}.png")
        # PNG بدون افت کیفیت
        rgb = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2RGB)
        Image.fromarray(rgb).save(path, format="PNG", compress_level=1)
        self.flash(f"Saved: {os.path.basename(path)}")
        return path

    def flash(self, text):
        self.feedback = text
        self.feedback_until = time.time() + 1.6

    def handle_keys(self, key):
        if key in (27, ord("q"), ord("Q")):
            return False
        if key in (ord("s"), ord("S")):
            self.save_png()
        elif key in (ord("c"), ord("C")):
            self.clear_page()
        elif key in (ord("n"), ord("N")):
            self._new_page()
            self.flash(f"New page {self.page_i + 1}")
        elif key in (ord("["),):
            if self.page_i > 0:
                self.page_i -= 1
                self.prev_draw = None
                self.smooth_x.clear()
                self.smooth_y.clear()
                self.flash(f"Page {self.page_i + 1}/{len(self.pages)}")
        elif key in (ord("]"),):
            if self.page_i < len(self.pages) - 1:
                self.page_i += 1
                self.prev_draw = None
                self.smooth_x.clear()
                self.smooth_y.clear()
                self.flash(f"Page {self.page_i + 1}/{len(self.pages)}")
        elif key in (ord("p"), ord("P")):
            self.pen_color_i = (self.pen_color_i + 1) % len(PEN_COLORS)
            self.flash("Pen color changed")
        elif key in (ord("b"), ord("B")):
            self.board_color_i = (self.board_color_i + 1) % len(BOARD_COLORS)
            self.recolor_board()
            self.flash("Board color changed")
        elif key in (ord("e"), ord("E")):
            # میانبر صفحه‌کلید برای پاک‌کن اجباری تا فریم بعد
            self.tool = "eraser"
            self.active_finger = "thumb"
            self.flash("Eraser hint: use thumb")
        return True

    def draw_ui_panel(self, h):
        panel = Image.new("RGB", (self.ui_w, h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(18)
        body = self.get_font(13)
        small = self.get_font(11)

        draw.text((14, 12), "AIR WHITEBOARD", font=title, fill=(255, 255, 255))
        draw.text((14, 38), self.persian("تخته سفید هوایی"), font=small, fill=(150, 160, 175))

        draw.text((14, 68), f"Tool: {self.tool}", font=body, fill=(120, 200, 255))
        draw.text((14, 90), f"Finger: {self.active_finger}", font=body, fill=(230, 230, 235))
        draw.text((14, 112), f"Page: {self.page_i + 1}/{len(self.pages)}", font=body, fill=(255, 193, 7))
        draw.text((14, 134), self.status[:28], font=small, fill=(180, 190, 200))

        # رنگ قلم
        draw.text((14, 168), "Pen color (P)", font=small, fill=(140, 150, 160))
        for i, col in enumerate(PEN_COLORS):
            x0 = 14 + i * 28
            draw.ellipse((x0, 190, x0 + 22, 212), fill=col)
            if i == self.pen_color_i:
                draw.ellipse((x0 - 2, 188, x0 + 24, 214), outline=(255, 255, 255), width=2)

        draw.text((14, 230), "Board color (B)", font=small, fill=(140, 150, 160))
        for i, col in enumerate(BOARD_COLORS):
            x0 = 14 + i * 36
            draw.rectangle((x0, 252, x0 + 28, 274), fill=col, outline=(80, 80, 80))
            if i == self.board_color_i:
                draw.rectangle((x0 - 2, 250, x0 + 30, 276), outline=(255, 255, 255), width=2)

        draw.text((14, 300), "Brush sizes", font=small, fill=(140, 150, 160))
        y = 322
        for name, r in FINGER_RADIUS.items():
            label = "ERASER" if name == "thumb" else name
            draw.text((14, y), f"{label}: {r}px", font=small, fill=(210, 215, 220))
            y += 20

        tips = [
            "Index/Middle/Ring/Pinky = pen",
            "Thumb = eraser",
            "S save PNG  |  C clear",
            "N new page  |  [ ] pages",
            "P pen color | B board",
            "Q / ESC exit",
        ]
        y = h - 150
        draw.text((14, y), self.persian("راهنما"), font=body, fill=(100, 180, 255))
        y += 24
        for t in tips:
            draw.text((14, y), t, font=small, fill=(170, 178, 188))
            y += 18

        if time.time() < self.feedback_until and self.feedback:
            draw.rectangle((10, h - 48, self.ui_w - 10, h - 14), fill=(40, 48, 60))
            draw.text((18, h - 42), self.feedback[:34], font=small, fill=(255, 220, 120))

        return cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)

    def setup_window(self, w, h):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        sw = 1400 if w < 1400 else min(w, 1800)
        sh = int(h * (sw / float(w)))
        cv2.resizeWindow(self.window_name, sw, min(sh, 950))
        self._window_ready = True

    def show(self, frame):
        if not self._window_ready:
            self.setup_window(frame.shape[1], frame.shape[0])
        cv2.imshow(self.window_name, frame)
        try:
            if cv2.getWindowProperty(self.window_name, cv2.WND_PROP_VISIBLE) < 1:
                raise SystemExit
        except SystemExit:
            raise
        except Exception:
            pass

    def process_hand(self, hand, cam_img):
        tool, finger, nx, ny = self.pick_active_tool(hand)
        guide = self.canvas.copy()
        if tool is None:
            self.prev_draw = None
            self.smooth_x.clear()
            self.smooth_y.clear()
            self.status = "Show a finger to draw"
            return guide

        self.tool = tool
        self.active_finger = finger
        cx, cy = self.cam_to_canvas(nx, ny)
        cx, cy = self.smooth_point(cx, cy)

        radius = FINGER_RADIUS.get(finger, 8)
        if tool == "eraser":
            color = (80, 80, 80)
            radius = max(radius, 26)
        else:
            color = PEN_COLORS[self.pen_color_i]
        cv2.circle(guide, (cx, cy), radius + 2, (0, 0, 0), 2, lineType=cv2.LINE_AA)
        cv2.circle(guide, (cx, cy), radius, color, 2, lineType=cv2.LINE_AA)

        if self.prev_draw is not None:
            px, py = self.prev_draw
            dist = math.hypot(cx - px, cy - py)
            if dist < 180:  # جلوگیری از خط پرت اگر ترک قطع شود
                self.draw_stroke(px, py, cx, cy, tool, finger)
                # راهنما را بعد از استروک تازه کن
                guide = self.canvas.copy()
                cv2.circle(guide, (cx, cy), radius + 2, (0, 0, 0), 2, lineType=cv2.LINE_AA)
                cv2.circle(guide, (cx, cy), radius, color, 2, lineType=cv2.LINE_AA)
                self.status = f"{'Erasing' if tool == 'eraser' else 'Drawing'} ({finger})"
            else:
                self.status = "Stroke reset"
        else:
            self.status = f"Ready ({finger})"

        self.prev_draw = (cx, cy)

        # نقطه روی پیش‌نمایش دوربین
        px_cam = int(nx * cam_img.shape[1])
        py_cam = int(ny * cam_img.shape[0])
        cv2.circle(cam_img, (px_cam, py_cam), 8, (0, 255, 180), 2)
        return guide

    def run(self):
        try:
            while self.cap.isOpened():
                try:
                    self.cap.grab()
                    ok, frame = self.cap.retrieve()
                    if not ok:
                        ok, frame = self.cap.read()
                        if not ok:
                            time.sleep(0.01)
                            continue

                    frame = cv2.flip(frame, 1)
                    self.cam_h, self.cam_w = frame.shape[:2]
                    self._frame_i += 1

                    proc_w = max(160, int(self.cam_w * self.process_scale))
                    proc_h = max(120, int(self.cam_h * self.process_scale))
                    small = cv2.resize(frame, (proc_w, proc_h))
                    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                    rgb.flags.writeable = False
                    results = self.hands.process(rgb)
                    rgb.flags.writeable = True

                    display_canvas = self.canvas.copy()
                    if results.multi_hand_landmarks:
                        hand = results.multi_hand_landmarks[0]
                        if self._frame_i % 2 == 0:
                            mp.solutions.drawing_utils.draw_landmarks(
                                frame, hand, self.mp_hands.HAND_CONNECTIONS
                            )
                        display_canvas = self.process_hand(hand, frame)
                    else:
                        self.prev_draw = None
                        self.smooth_x.clear()
                        self.smooth_y.clear()
                        self.status = "Waiting for hand"

                    # پیش‌نمایش دوربین گوشه بوم نمایشی
                    preview = cv2.resize(
                        frame,
                        (self.preview_w, int(self.preview_w * self.cam_h / max(1, self.cam_w))),
                    )
                    view = cv2.resize(display_canvas, (1280, 720), interpolation=cv2.INTER_AREA)
                    ph, pw = preview.shape[:2]
                    view[12 : 12 + ph, 12 : 12 + pw] = preview
                    cv2.rectangle(view, (12, 12), (12 + pw, 12 + ph), (255, 255, 255), 1)

                    panel = self.draw_ui_panel(view.shape[0])
                    out = cv2.hconcat([view, panel])
                    self.show(out)

                    key = cv2.waitKey(1) & 0xFF
                    if key != 255 and not self.handle_keys(key):
                        break
                except SystemExit:
                    break
                except KeyboardInterrupt:
                    raise
                except Exception:
                    time.sleep(0.005)
                    continue
        except KeyboardInterrupt:
            pass
        finally:
            try:
                self.hands.close()
            except Exception:
                pass
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Air Whiteboard closed.")


if __name__ == "__main__":
    if platform.system() == "Linux" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("Error: No display detected.")
        sys.exit(1)
    AirWhiteboard().run()
