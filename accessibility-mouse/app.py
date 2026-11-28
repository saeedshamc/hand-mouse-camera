import cv2
import mediapipe as mp
import math
import time
import os
import platform
import sys
import ctypes
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import pyautogui

try:
    import mss
except ImportError:
    mss = None


class AccessibilityMouse:
    """
    کنترل ماوس آهسته + کلیک با نگه‌داشتن (dwell) + ذره‌بین اطراف نشانگر.
    """

    def __init__(self):
        if platform.system() == "Windows":
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.55,
        )

        self.screen_w, self.screen_h = pyautogui.size()
        self.screen_x = 0
        self.screen_y = 0

        # سرعت آهسته‌تر از موس معمولی
        self.sensitivity = 0.85
        self.max_step = 28.0
        self.move_deadzone = 1.2
        self.history_x = deque(maxlen=6)
        self.history_y = deque(maxlen=6)
        self.prev_x = self.screen_w / 2
        self.prev_y = self.screen_h / 2
        self.cursor_ready = False

        # dwell click
        self.dwell_seconds = 0.85
        self.dwell_radius = 18.0
        self.dwell_anchor = None
        self.dwell_start = None
        self.last_click_time = 0
        self.click_cooldown = 1.1

        # magnifier
        self.zoom = 2.6
        self.mag_src = 120  # half-size source crop
        self.mag_view = 280
        self.sct = mss.mss() if mss is not None else None

        self.cam_w, self.cam_h = 640, 480
        self.process_scale = 0.85
        self.margin = 0.12
        self.window_name = "Accessibility Mouse"
        self.mag_window = "Magnifier"
        self.panel_w = 300
        self.status = "Ready"
        self.feedback = ""
        self.feedback_until = 0
        self._font_cache = {}
        self._frame_i = 0
        self._window_ready = False
        self._ema_cam = None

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

        self._apply_box()

    def _apply_box(self):
        self.box_x = int(self.cam_w * self.margin)
        self.box_y = int(self.cam_h * self.margin)
        self.box_w = max(1, self.cam_w - 2 * self.box_x)
        self.box_h = max(1, self.cam_h - 2 * self.box_y)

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

    def flash(self, text):
        self.feedback = text
        self.feedback_until = time.time() + 1.3

    def tip_point(self, hand):
        tip = hand.landmark[8]
        dip = hand.landmark[7]
        x = (tip.x * 0.8 + dip.x * 0.2) * self.cam_w
        y = (tip.y * 0.8 + dip.y * 0.2) * self.cam_h
        if self._ema_cam is None:
            self._ema_cam = [x, y]
        else:
            self._ema_cam[0] = self._ema_cam[0] * 0.45 + x * 0.55
            self._ema_cam[1] = self._ema_cam[1] * 0.45 + y * 0.55
        return self._ema_cam[0], self._ema_cam[1]

    def map_to_screen(self, cam_x, cam_y):
        nx = (cam_x - self.box_x) / float(self.box_w)
        ny = (cam_y - self.box_y) / float(self.box_h)
        nx = 0.5 + (nx - 0.5) * self.sensitivity
        ny = 0.5 + (ny - 0.5) * self.sensitivity
        nx = 0 if nx < 0 else 1 if nx > 1 else nx
        ny = 0 if ny < 0 else 1 if ny > 1 else ny
        return self.screen_x + nx * (self.screen_w - 1), self.screen_y + ny * (
            self.screen_h - 1
        )

    def smooth(self, x, y):
        self.history_x.append(x)
        self.history_y.append(y)
        ax = sum(self.history_x) / len(self.history_x)
        ay = sum(self.history_y) / len(self.history_y)
        if not self.cursor_ready:
            self.prev_x, self.prev_y = ax, ay
            self.cursor_ready = True
            return ax, ay

        dx, dy = ax - self.prev_x, ay - self.prev_y
        dist = math.hypot(dx, dy)
        if dist < 2:
            alpha = 0.22
        elif dist < 12:
            alpha = 0.40
        else:
            alpha = 0.55

        tx = self.prev_x + dx * alpha
        ty = self.prev_y + dy * alpha

        # سقف سرعت آهسته
        step = math.hypot(tx - self.prev_x, ty - self.prev_y)
        if step > self.max_step and step > 0:
            s = self.max_step / step
            tx = self.prev_x + (tx - self.prev_x) * s
            ty = self.prev_y + (ty - self.prev_y) * s
        return tx, ty

    def update_dwell(self, x, y):
        now = time.time()
        if self.dwell_anchor is None:
            self.dwell_anchor = (x, y)
            self.dwell_start = now
            return 0.0

        if math.hypot(x - self.dwell_anchor[0], y - self.dwell_anchor[1]) > self.dwell_radius:
            self.dwell_anchor = (x, y)
            self.dwell_start = now
            return 0.0

        progress = (now - self.dwell_start) / self.dwell_seconds
        if progress >= 1.0 and now - self.last_click_time > self.click_cooldown:
            try:
                pyautogui.click()
                self.last_click_time = now
                self.flash("Dwell click")
                self.status = "Clicked"
            except Exception:
                self.flash("Click failed")
            self.dwell_start = now  # reset after click
            return 0.0
        return max(0.0, min(1.0, progress))

    def capture_magnifier(self, cx, cy):
        if self.sct is None:
            # fallback ساده بدون mss
            canvas = np.full((self.mag_view, self.mag_view, 3), 40, dtype=np.uint8)
            cv2.putText(
                canvas,
                "pip install mss",
                (30, self.mag_view // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (200, 200, 200),
                1,
            )
            return canvas

        half = self.mag_src
        left = int(max(0, min(self.screen_w - 2 * half, cx - half)))
        top = int(max(0, min(self.screen_h - 2 * half, cy - half)))
        monitor = {"left": left, "top": top, "width": 2 * half, "height": 2 * half}
        try:
            shot = np.array(self.sct.grab(monitor))
            bgr = cv2.cvtColor(shot, cv2.COLOR_BGRA2BGR)
            zoomed = cv2.resize(
                bgr, (self.mag_view, self.mag_view), interpolation=cv2.INTER_LINEAR
            )
            # صلیب مرکز
            c = self.mag_view // 2
            cv2.line(zoomed, (c - 14, c), (c + 14, c), (0, 220, 255), 1)
            cv2.line(zoomed, (c, c - 14), (c, c + 14), (0, 220, 255), 1)
            cv2.circle(zoomed, (c, c), 10, (0, 220, 255), 1)
            return zoomed
        except Exception:
            return np.full((self.mag_view, self.mag_view, 3), 30, dtype=np.uint8)

    def draw_dwell_ring(self, img, progress):
        if progress <= 0:
            return img
        overlay = img.copy()
        center = (self.cam_w - 70, 70)
        radius = 34
        cv2.circle(overlay, center, radius, (40, 40, 40), -1)
        cv2.circle(overlay, center, radius, (80, 80, 80), 2)
        # قوس پیشرفت
        end_angle = int(360 * progress)
        cv2.ellipse(
            overlay,
            center,
            (radius, radius),
            -90,
            0,
            end_angle,
            (80, 220, 120),
            5,
        )
        return cv2.addWeighted(overlay, 0.85, img, 0.15, 0)

    def draw_panel(self, h, progress):
        panel = Image.new("RGB", (self.panel_w, h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(17)
        body = self.get_font(13)
        small = self.get_font(11)

        draw.text((14, 12), "ACCESSIBILITY", font=title, fill=(255, 255, 255))
        draw.text((14, 36), self.persian("موس آهسته + ذره‌بین + کلیک نگه‌داشتن"), font=small, fill=(150, 160, 175))
        draw.text((14, 70), self.status[:34], font=body, fill=(120, 200, 255))
        draw.text((14, 96), f"Dwell: {int(progress * 100)}%", font=body, fill=(255, 193, 7))
        draw.text((14, 122), f"Speed cap: {int(self.max_step)} px/frame", font=small, fill=(200, 205, 210))
        draw.text((14, 144), f"Zoom: x{self.zoom:.1f}", font=small, fill=(200, 205, 210))

        y = 180
        tips = [
            ("Hold still", "برای کلیک ثابت بمان"),
            ("Move slow", "حرکت آهسته و پایدار"),
            ("Magnifier", "پنجره ذره‌بین کنار کار"),
            ("+/-", "زوم ذره‌بین"),
            ("1/2", "کندتر / کمی سریع‌تر"),
            ("Q/ESC", "خروج"),
        ]
        draw.text((14, y), self.persian("راهنما"), font=body, fill=(100, 180, 255))
        y += 26
        for en, fa in tips:
            draw.text((14, y), en, font=small, fill=(220, 225, 230))
            draw.text((14, y + 16), self.persian(fa), font=small, fill=(140, 150, 160))
            y += 42

        if time.time() < self.feedback_until and self.feedback:
            draw.rectangle((10, h - 48, self.panel_w - 10, h - 14), fill=(40, 48, 60))
            draw.text((18, h - 42), self.feedback[:32], font=small, fill=(255, 220, 120))

        return cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)

    def setup_windows(self, w, h):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, min(1100, w), min(700, h))
        cv2.namedWindow(self.mag_window, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.mag_window, self.mag_view + 20, self.mag_view + 20)
        self._window_ready = True

    def show(self, frame, mag):
        if not self._window_ready:
            self.setup_windows(frame.shape[1], frame.shape[0])
        cv2.imshow(self.window_name, frame)
        cv2.imshow(self.mag_window, mag)
        try:
            if cv2.getWindowProperty(self.window_name, cv2.WND_PROP_VISIBLE) < 1:
                raise SystemExit
        except SystemExit:
            raise
        except Exception:
            pass

    def handle_keys(self, key):
        if key in (27, ord("q"), ord("Q")):
            return False
        if key in (ord("+"), ord("=")):
            self.zoom = min(4.5, self.zoom + 0.2)
            self.mag_src = max(60, int(120 / (self.zoom / 2.6)))
            self.flash(f"Zoom x{self.zoom:.1f}")
        elif key in (ord("-"), ord("_")):
            self.zoom = max(1.6, self.zoom - 0.2)
            self.mag_src = max(60, int(120 / (self.zoom / 2.6)))
            self.flash(f"Zoom x{self.zoom:.1f}")
        elif key == ord("1"):
            self.max_step = max(12.0, self.max_step - 4)
            self.flash(f"Slower ({int(self.max_step)})")
        elif key == ord("2"):
            self.max_step = min(48.0, self.max_step + 4)
            self.flash(f"Faster ({int(self.max_step)})")
        return True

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
                    self._apply_box()
                    self._frame_i += 1

                    small = cv2.resize(
                        frame,
                        (
                            max(160, int(self.cam_w * self.process_scale)),
                            max(120, int(self.cam_h * self.process_scale)),
                        ),
                    )
                    rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                    rgb.flags.writeable = False
                    results = self.hands.process(rgb)
                    rgb.flags.writeable = True

                    progress = 0.0
                    cx, cy = self.prev_x, self.prev_y

                    if results.multi_hand_landmarks:
                        hand = results.multi_hand_landmarks[0]
                        if self._frame_i % 2 == 0:
                            mp.solutions.drawing_utils.draw_landmarks(
                                frame, hand, self.mp_hands.HAND_CONNECTIONS
                            )
                        cam_x, cam_y = self.tip_point(hand)
                        mapped_x, mapped_y = self.map_to_screen(cam_x, cam_y)
                        tx, ty = self.smooth(mapped_x, mapped_y)
                        if math.hypot(tx - self.prev_x, ty - self.prev_y) > self.move_deadzone:
                            try:
                                pyautogui.moveTo(int(tx), int(ty))
                                self.prev_x, self.prev_y = float(int(tx)), float(int(ty))
                                self.status = "Moving (slow)"
                            except Exception:
                                pass
                        else:
                            self.status = "Holding for click..."

                        cx, cy = self.prev_x, self.prev_y
                        progress = self.update_dwell(cx, cy)
                        cv2.circle(
                            frame,
                            (int(cam_x), int(cam_y)),
                            8,
                            (0, 255, 180),
                            2,
                        )
                    else:
                        self._ema_cam = None
                        self.dwell_anchor = None
                        self.dwell_start = None
                        self.status = "Waiting for hand"

                    cv2.rectangle(
                        frame,
                        (self.box_x, self.box_y),
                        (self.box_x + self.box_w, self.box_y + self.box_h),
                        (70, 90, 110),
                        1,
                    )
                    frame = self.draw_dwell_ring(frame, progress)
                    panel = self.draw_panel(frame.shape[0], progress)
                    if panel.shape[0] != frame.shape[0]:
                        panel = cv2.resize(panel, (self.panel_w, frame.shape[0]))
                    out = cv2.hconcat([frame, panel])
                    mag = self.capture_magnifier(cx, cy)
                    self.show(out, mag)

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
            if self.sct is not None:
                try:
                    self.sct.close()
                except Exception:
                    pass
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Accessibility Mouse closed.")


if __name__ == "__main__":
    if platform.system() == "Linux" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("Error: No display detected.")
        sys.exit(1)
    AccessibilityMouse().run()
