import cv2
import mediapipe as mp
import math
import time
import os
import platform
import sys
import ctypes
from ctypes import wintypes
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import pyautogui


# --- Win32 helpers (جابه‌جایی / ریسایز پنجره) ---
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
MONITOR_DEFAULTTONEAREST = 2


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_ulong),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", ctypes.c_ulong),
    ]


def _dpi_aware():
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


def window_from_point(x, y):
    pt = POINT(int(x), int(y))
    hwnd = user32.WindowFromPoint(pt)
    if not hwnd:
        return None
    # به ریشهٔ قابل‌جابه‌جایی برو
    GA_ROOT = 2
    root = user32.GetAncestor(hwnd, GA_ROOT)
    return root or hwnd


def get_window_rect(hwnd):
    rect = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def set_window_pos(hwnd, x, y, w, h, flags=SWP_NOZORDER | SWP_NOACTIVATE):
    return bool(
        user32.SetWindowPos(
            hwnd, 0, int(x), int(y), int(max(200, w)), int(max(150, h)), flags
        )
    )


def is_own_window(hwnd, title_substr):
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return title_substr.lower() in buf.value.lower()


class VisionWindows:
    def __init__(self):
        if platform.system() != "Windows":
            print("Vision Windows فعلاً برای Windows طراحی شده است.")
            sys.exit(1)

        _dpi_aware()
        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=2,
            model_complexity=0,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.55,
        )

        self.screen_w, self.screen_h = pyautogui.size()
        self.cam_w, self.cam_h = 640, 480
        self.process_scale = 0.8
        self.window_name = "Vision Windows"
        self.panel_w = 320

        self.mode = "idle"  # idle | move | resize | swipe
        self.status = "Ready"
        self.feedback = ""
        self.feedback_until = 0

        self.grab_hwnd = None
        self.grab_offset = (0, 0)
        self.grab_size = (0, 0)
        self.fist_hold = 0
        self.resize_base_dist = None
        self.resize_base_rect = None
        self.swipe_hist = deque(maxlen=8)
        self.last_swipe_time = 0
        self.last_action_time = 0

        self._font_cache = {}
        self._frame_i = 0
        self._window_ready = False

        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cam_w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cam_h)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        try:
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass

    def persian(self, text):
        return get_display(arabic_reshaper.reshape(text))

    def get_font(self, size):
        cached = self._font_cache.get(size)
        if cached is not None:
            return cached
        paths = [r"C:\Windows\Fonts\tahoma.ttf", r"C:\Windows\Fonts\segoeui.ttf"]
        font = ImageFont.load_default()
        for path in paths:
            if os.path.exists(path):
                font = ImageFont.truetype(path, size)
                break
        self._font_cache[size] = font
        return font

    def flash(self, text):
        self.feedback = text
        self.feedback_until = time.time() + 1.4

    def finger_states(self, hand):
        wrist = hand.landmark[0]
        folded = []
        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
            t = hand.landmark[tip]
            p = hand.landmark[pip]
            folded.append(
                math.hypot(t.x - wrist.x, t.y - wrist.y)
                < math.hypot(p.x - wrist.x, p.y - wrist.y)
            )
        return folded

    def is_fist(self, hand):
        return sum(self.finger_states(hand)) >= 3

    def is_open(self, hand):
        return sum(self.finger_states(hand)) == 0

    def palm_point(self, hand):
        ids = (0, 5, 9, 13, 17)
        x = sum(hand.landmark[i].x for i in ids) / len(ids)
        y = sum(hand.landmark[i].y for i in ids) / len(ids)
        return x, y

    def map_to_screen(self, nx, ny):
        # کمی حاشیه برای کنترل راحت‌تر
        m = 0.10
        x = (nx - m) / max(1e-6, 1 - 2 * m)
        y = (ny - m) / max(1e-6, 1 - 2 * m)
        x = 0 if x < 0 else 1 if x > 1 else x
        y = 0 if y < 0 else 1 if y > 1 else y
        return int(x * (self.screen_w - 1)), int(y * (self.screen_h - 1))

    def hand_pair_distance(self, h1, h2):
        p1 = self.palm_point(h1)
        p2 = self.palm_point(h2)
        return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

    def begin_move(self, sx, sy):
        hwnd = window_from_point(sx, sy)
        if not hwnd or is_own_window(hwnd, self.window_name):
            self.status = "No window under cursor"
            return False
        rect = get_window_rect(hwnd)
        if not rect:
            return False
        x, y, w, h = rect
        self.grab_hwnd = hwnd
        self.grab_offset = (sx - x, sy - y)
        self.grab_size = (w, h)
        self.mode = "move"
        self.flash("Moving window")
        return True

    def update_move(self, sx, sy):
        if not self.grab_hwnd:
            return
        ox, oy = self.grab_offset
        w, h = self.grab_size
        nx, ny = sx - ox, sy - oy
        set_window_pos(self.grab_hwnd, nx, ny, w, h, SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOSIZE)
        self.status = "Moving window"

    def end_grab(self):
        self.grab_hwnd = None
        self.grab_offset = (0, 0)
        self.resize_base_dist = None
        self.resize_base_rect = None
        self.fist_hold = 0
        if self.mode in ("move", "resize"):
            self.flash("Released")
        self.mode = "idle"

    def begin_resize(self, h1, h2, sx, sy):
        hwnd = self.grab_hwnd or window_from_point(sx, sy)
        if not hwnd or is_own_window(hwnd, self.window_name):
            # اگر زیر پنجره نبود، پنجره پیش‌زمینه
            hwnd = user32.GetForegroundWindow()
            if not hwnd or is_own_window(hwnd, self.window_name):
                self.status = "No window to resize"
                return False
        rect = get_window_rect(hwnd)
        if not rect:
            return False
        self.grab_hwnd = hwnd
        self.resize_base_dist = max(0.05, self.hand_pair_distance(h1, h2))
        self.resize_base_rect = rect
        self.mode = "resize"
        self.flash("Resizing window")
        return True

    def update_resize(self, h1, h2):
        if not self.grab_hwnd or not self.resize_base_dist or not self.resize_base_rect:
            return
        dist = max(0.05, self.hand_pair_distance(h1, h2))
        scale = dist / self.resize_base_dist
        scale = 0.55 if scale < 0.55 else 1.8 if scale > 1.8 else scale
        x, y, w, h = self.resize_base_rect
        cx, cy = x + w / 2, y + h / 2
        nw, nh = int(w * scale), int(h * scale)
        nx, ny = int(cx - nw / 2), int(cy - nh / 2)
        set_window_pos(self.grab_hwnd, nx, ny, nw, nh)
        self.status = f"Resizing x{scale:.2f}"

    def maybe_swipe(self, palm_x):
        self.swipe_hist.append((time.time(), palm_x))
        if len(self.swipe_hist) < 5:
            return
        t0, x0 = self.swipe_hist[0]
        t1, x1 = self.swipe_hist[-1]
        dt = max(1e-3, t1 - t0)
        if dt > 0.45:
            return
        dx = x1 - x0
        if abs(dx) < 0.22:
            return
        if time.time() - self.last_swipe_time < 1.0:
            return
        self.last_swipe_time = time.time()
        # سوایپ به راست = دسکتاپ قبلی، چپ = بعدی (آینه دوربین)
        try:
            if dx > 0:
                pyautogui.hotkey("ctrl", "win", "left")
                self.flash("Desktop ←")
            else:
                pyautogui.hotkey("ctrl", "win", "right")
                self.flash("Desktop →")
            self.mode = "swipe"
            self.status = "Virtual desktop switch"
        except Exception:
            self.flash("Desktop switch failed")

    def draw_panel(self, h):
        panel = Image.new("RGB", (self.panel_w, h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(18)
        body = self.get_font(13)
        small = self.get_font(11)

        draw.text((14, 12), "VISION WINDOWS", font=title, fill=(255, 255, 255))
        draw.text((14, 38), self.persian("کنترل پنجره مثل VisionOS"), font=small, fill=(150, 160, 175))
        draw.text((14, 70), f"Mode: {self.mode}", font=body, fill=(120, 200, 255))
        draw.text((14, 94), self.status[:34], font=body, fill=(230, 230, 235))

        guides = [
            ("Fist (1 hand)", "جابه‌جایی پنجره زیر نشانگر"),
            ("Two open hands", "از هم = بزرگ، نزدیک = کوچک"),
            ("Open swipe L/R", "تعویض دسکتاپ مجازی"),
            ("Open hand", "رها کردن"),
        ]
        y = 140
        draw.text((14, y), self.persian("ژست‌ها"), font=body, fill=(100, 180, 255))
        y += 28
        for en, fa in guides:
            draw.text((14, y), en, font=small, fill=(220, 225, 230))
            draw.text((14, y + 16), self.persian(fa), font=small, fill=(140, 150, 160))
            y += 44

        draw.text((14, h - 40), "Q / ESC exit", font=small, fill=(255, 255, 255))
        if time.time() < self.feedback_until and self.feedback:
            draw.rectangle((10, h - 78, self.panel_w - 10, h - 48), fill=(40, 48, 60))
            draw.text((18, h - 72), self.feedback[:32], font=small, fill=(255, 220, 120))

        return cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)

    def setup_window(self, w, h):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, min(1100, w), min(700, h))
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

                    hands = []
                    if results.multi_hand_landmarks:
                        for hand in results.multi_hand_landmarks:
                            hands.append(hand)
                            if self._frame_i % 2 == 0:
                                mp.solutions.drawing_utils.draw_landmarks(
                                    frame, hand, self.mp_hands.HAND_CONNECTIONS
                                )

                    if len(hands) == 0:
                        if self.mode in ("move", "resize"):
                            self.end_grab()
                        self.status = "Waiting for hands"
                    elif len(hands) == 1:
                        hand = hands[0]
                        px, py = self.palm_point(hand)
                        sx, sy = self.map_to_screen(px, py)
                        # نشانگر راهنما (بدون قفل موس دائم مگر درگ)
                        if self.mode != "move":
                            try:
                                pyautogui.moveTo(sx, sy)
                            except Exception:
                                pass

                        if self.is_fist(hand):
                            self.fist_hold += 1
                            if self.mode == "move":
                                self.update_move(sx, sy)
                            elif self.fist_hold >= 3:
                                self.begin_move(sx, sy)
                        else:
                            if self.mode == "move":
                                self.end_grab()
                            self.fist_hold = 0
                            if self.is_open(hand):
                                self.maybe_swipe(px)
                                self.status = "Open hand — swipe for desktops"
                            else:
                                self.status = "Point / fist to grab"
                    else:
                        # دو دست: ریسایز
                        h1, h2 = hands[0], hands[1]
                        p1 = self.palm_point(h1)
                        mid_x = (p1[0] + self.palm_point(h2)[0]) / 2
                        mid_y = (p1[1] + self.palm_point(h2)[1]) / 2
                        sx, sy = self.map_to_screen(mid_x, mid_y)

                        both_open = self.is_open(h1) and self.is_open(h2)
                        if both_open:
                            if self.mode != "resize":
                                self.begin_resize(h1, h2, sx, sy)
                            else:
                                self.update_resize(h1, h2)
                        else:
                            if self.mode == "resize":
                                self.end_grab()
                            self.status = "Open both hands to resize"

                    panel = self.draw_panel(frame.shape[0])
                    # اگر ارتفاع پنل فرق داشت هم‌اندازه کن
                    if panel.shape[0] != frame.shape[0]:
                        panel = cv2.resize(panel, (self.panel_w, frame.shape[0]))
                    out = cv2.hconcat([frame, panel])
                    self.show(out)

                    key = cv2.waitKey(1) & 0xFF
                    if key in (27, ord("q"), ord("Q")):
                        break
                except SystemExit:
                    break
                except KeyboardInterrupt:
                    raise
                except Exception:
                    if self.mode in ("move", "resize"):
                        self.end_grab()
                    time.sleep(0.005)
                    continue
        except KeyboardInterrupt:
            pass
        finally:
            self.end_grab()
            try:
                self.hands.close()
            except Exception:
                pass
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Vision Windows closed.")


if __name__ == "__main__":
    VisionWindows().run()
