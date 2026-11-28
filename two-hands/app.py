import cv2
import mediapipe as mp
import pyautogui
import math
import time
import ctypes
import os
import platform
import sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display


RIGHT_TESTS = [
    ("r_move", "R Move palm", "راست: حرکت"),
    ("r_click", "R Thumb+Index", "راست: کلیک"),
    ("r_double", "R Thumb+Middle", "راست: دوبل"),
    ("r_right", "R Thumb+Ring", "راست: راست‌کلیک"),
    ("r_drag", "R Fist drag", "راست: درگ"),
    ("r_scroll", "R Index+Pinky", "راست: اسکرول"),
]

LEFT_TESTS = [
    ("l_copy", "L Fist = Copy", "چپ: کپی"),
    ("l_paste", "L Thumb+Index", "چپ: پیست"),
    ("l_cut", "L Thumb+Middle", "چپ: برش"),
    ("l_undo", "L Victory", "چپ: Undo"),
    ("l_vol_up", "L Index = Vol+", "چپ: صدای+"),
    ("l_vol_down", "L Pinky = Vol-", "چپ: صدای-"),
    ("l_alt_tab", "L Index+Pinky", "چپ: تعویض پنجره"),
    ("l_zoom", "L 3 fingers zoom", "چپ: زوم"),
    ("l_lock", "L Thumb+Ring", "چپ: قفل ماوس"),
    ("l_shot", "L Thumb+Pinky", "چپ: اسکرین‌شات"),
]


class TwoHandMouse:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        # model_complexity=0 برای دو دست خیلی سبک‌تر است و از هنگ جلوگیری می‌کند
        self.hands = self.mp_hands.Hands(
            max_num_hands=2,
            model_complexity=0,
            min_detection_confidence=0.68,
            min_tracking_confidence=0.55,
        )

        self.screen_x, self.screen_y, self.screen_w, self.screen_h = self._detect_screen()
        self.screen_ratio = self.screen_w / self.screen_h

        self.prev_x, self.prev_y = 0.0, 0.0
        self.history_x = deque(maxlen=4)
        self.history_y = deque(maxlen=4)
        self.cursor_initialized = False
        self.move_deadzone = 0.6
        self.edge_pad = 3
        self.max_step = 95.0
        # حساس ولی بدون پرش وحشی
        self.sensitivity = 1.22
        self.fist_hold_frames = 0
        self.open_hold_frames = 0
        self.drag_start_grace = 0
        self.hand_lost_frames = 0
        self.hand_lost_limit = 18
        self.last_action_time = 0
        self.last_left_action_time = 0
        self.dragging = False
        self.last_scroll_y = 0
        self.last_zoom_y = 0
        self.mouse_enabled = True
        self.test_mode = False
        self.test_passed = {k: False for k, _, _ in RIGHT_TESTS + LEFT_TESTS}
        self.feedback_text = ""
        self.feedback_until = 0
        self.panel_page = 0
        self._pinch_index = False
        self._pinch_middle = False
        self._pinch_ring = False
        self._left_pinch_index = False
        self._left_pinch_middle = False
        self._left_pinch_ring = False
        self._left_pinch_pinky = False
        self._ema_cam_x = None
        self._ema_cam_y = None
        self._last_right_wrist = None
        self._last_left_wrist = None

        self.window_name = "Two Hand Mouse Camera"
        self.panel_ratio = 0.40
        self.min_panel_width = 300
        self.max_panel_width = 480
        self.panel_width = 400
        self.cam_w, self.cam_h = 640, 480
        self.ref_cam_w = 640
        self.process_scale = 0.85

        self._font_cache = {}
        self._persian_cache = {}
        self._panel_cache = None
        self._panel_cache_key = None
        self._frame_i = 0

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
        self._apply_control_box()

        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0

    def clamp_screen(self, x, y):
        pad = self.edge_pad
        min_x = self.screen_x + pad
        max_x = self.screen_x + self.screen_w - pad - 1
        min_y = self.screen_y + pad
        max_y = self.screen_y + self.screen_h - pad - 1
        if max_x < min_x:
            min_x = max_x = self.screen_x + self.screen_w // 2
        if max_y < min_y:
            min_y = max_y = self.screen_y + self.screen_h // 2
        x = min_x if x < min_x else max_x if x > max_x else x
        y = min_y if y < min_y else max_y if y > max_y else y
        return float(x), float(y)

    def limit_step(self, target_x, target_y):
        dx = target_x - self.prev_x
        dy = target_y - self.prev_y
        dist = math.hypot(dx, dy)
        limit = 55.0 if (self.dragging or self.drag_start_grace > 0) else self.max_step
        if dist > limit and dist > 0:
            scale = limit / dist
            target_x = self.prev_x + dx * scale
            target_y = self.prev_y + dy * scale
        return target_x, target_y

    def safe_move_to(self, x, y):
        pyautogui.FAILSAFE = False
        x, y = self.clamp_screen(x, y)
        ix, iy = int(round(x)), int(round(y))
        try:
            pyautogui.moveTo(ix, iy)
            return float(ix), float(iy)
        except Exception:
            return self.prev_x, self.prev_y

    def safe_mouse_down(self):
        pyautogui.FAILSAFE = False
        try:
            self.safe_move_to(self.prev_x, self.prev_y)
            pyautogui.mouseDown()
            return True
        except Exception:
            return False

    def safe_mouse_up(self):
        pyautogui.FAILSAFE = False
        try:
            pyautogui.mouseUp()
        except Exception:
            pass

    def begin_drag(self):
        self.history_x.clear()
        self.history_y.clear()
        self.history_x.append(self.prev_x)
        self.history_y.append(self.prev_y)
        self.cursor_initialized = True
        self.drag_start_grace = 8
        if self.test_mode:
            self.dragging = True
            return True
        if self.safe_mouse_down():
            self.dragging = True
            return True
        self.dragging = False
        return False

    def end_drag(self):
        was_dragging = self.dragging
        self.dragging = False
        self.fist_hold_frames = 0
        self.open_hold_frames = 0
        self.drag_start_grace = 0
        if was_dragging and not self.test_mode:
            self.safe_mouse_up()
        return was_dragging

    def _apply_control_box(self):
        # کادر متعادل: حساس، ولی لبه‌ها زود اشباع نشوند (علت پرش)
        self.margin_x = max(32, int(self.cam_w * 0.14))
        self.box_w = max(1, self.cam_w - (2 * self.margin_x))
        self.box_h = max(1, int(self.box_w / self.screen_ratio))
        if self.box_h > self.cam_h - 20:
            self.box_h = self.cam_h - 20
            self.box_w = max(1, int(self.box_h * self.screen_ratio))
            self.margin_x = max(0, (self.cam_w - self.box_w) // 2)
        self.margin_y = max(0, (self.cam_h - self.box_h) // 2)
        self.panel_width = int(
            min(self.max_panel_width, max(self.min_panel_width, self.cam_w * self.panel_ratio))
        )

    def sync_frame_size(self, img):
        h, w = img.shape[:2]
        if w == self.cam_w and h == self.cam_h:
            return
        self.cam_w, self.cam_h = w, h
        self._apply_control_box()

    def px(self, value):
        return value * (self.cam_w / self.ref_cam_w)

    def reset_cursor_tracking(self):
        self.history_x.clear()
        self.history_y.clear()
        self.cursor_initialized = False
        self._ema_cam_x = None
        self._ema_cam_y = None

    def note_hand_seen(self):
        self.hand_lost_frames = 0

    def note_hand_lost(self):
        """فقط بعد از چند فریم متوالی ریست کن تا قطع لحظه‌ای باعث پرش نشود."""
        self.hand_lost_frames += 1
        if self.hand_lost_frames == 1:
            self.reset_pinch_latches()
        if self.hand_lost_frames >= self.hand_lost_limit:
            if self.dragging:
                self.end_drag()
            self.reset_cursor_tracking()
            self._last_right_wrist = None
            self.hand_lost_frames = self.hand_lost_limit

    def resolve_hand_side(self, hand_landmarks, labeled_side, score):
        """چسبندگی چپ/راست تا هیبریدی تشخیص عوض نشود."""
        wrist_x = hand_landmarks.landmark[0].x
        if score >= 0.82:
            side = labeled_side
        elif self._last_right_wrist is not None and abs(wrist_x - self._last_right_wrist) < 0.20:
            side = "Right"
        elif self._last_left_wrist is not None and abs(wrist_x - self._last_left_wrist) < 0.20:
            side = "Left"
        elif score >= 0.55:
            side = labeled_side
        else:
            side = "Right" if wrist_x >= 0.5 else "Left"

        if side == "Right":
            self._last_right_wrist = wrist_x
        else:
            self._last_left_wrist = wrist_x
        return side

    def stable_palm_point(self, hand_landmarks):
        ids = (0, 5, 9, 13, 17)
        xs = [hand_landmarks.landmark[i].x for i in ids]
        ys = [hand_landmarks.landmark[i].y for i in ids]
        return (sum(xs) / len(xs)) * self.cam_w, (sum(ys) / len(ys)) * self.cam_h

    def cursor_anchor_point(self, hand_landmarks, prefer_palm=False):
        """نوک سبابه با EMA تا لرزش landmark باعث پرش نشود."""
        if prefer_palm:
            cam_x, cam_y = self.stable_palm_point(hand_landmarks)
        else:
            tip = hand_landmarks.landmark[8]
            dip = hand_landmarks.landmark[7]
            cam_x = (tip.x * 0.82 + dip.x * 0.18) * self.cam_w
            cam_y = (tip.y * 0.82 + dip.y * 0.18) * self.cam_h

        if self._ema_cam_x is None:
            self._ema_cam_x, self._ema_cam_y = cam_x, cam_y
        else:
            self._ema_cam_x = self._ema_cam_x * 0.35 + cam_x * 0.65
            self._ema_cam_y = self._ema_cam_y * 0.35 + cam_y * 0.65
        return self._ema_cam_x, self._ema_cam_y

    def map_to_screen(self, cam_x, cam_y):
        """نگاشت کادر کنترل → صفحه با ضریب حساسیت حول مرکز."""
        nx = (cam_x - self.margin_x) / max(1.0, float(self.box_w))
        ny = (cam_y - self.margin_y) / max(1.0, float(self.box_h))
        gain = getattr(self, "sensitivity", 1.0)
        nx = 0.5 + (nx - 0.5) * gain
        ny = 0.5 + (ny - 0.5) * gain
        nx = 0.0 if nx < 0.0 else 1.0 if nx > 1.0 else nx
        ny = 0.0 if ny < 0.0 else 1.0 if ny > 1.0 else ny
        screen_x = self.screen_x + nx * (self.screen_w - 1)
        screen_y = self.screen_y + ny * (self.screen_h - 1)
        return screen_x, screen_y

    def hand_scale(self, hand_landmarks):
        w = hand_landmarks.landmark[0]
        m = hand_landmarks.landmark[9]
        return max(0.04, math.hypot(w.x - m.x, w.y - m.y))

    def pinch_ratio(self, hand_landmarks, tip_id):
        thumb = hand_landmarks.landmark[4]
        tip = hand_landmarks.landmark[tip_id]
        return math.hypot(thumb.x - tip.x, thumb.y - tip.y) / self.hand_scale(hand_landmarks)

    def is_open_palm(self, hand_landmarks, folded):
        """کف دست باز: هیچ کلیک/میانبری نباید شلیک شود."""
        if sum(folded) != 0:
            return False
        return (
            self.pinch_ratio(hand_landmarks, 8) > 0.55
            and self.pinch_ratio(hand_landmarks, 12) > 0.55
            and self.pinch_ratio(hand_landmarks, 16) > 0.55
            and self.pinch_ratio(hand_landmarks, 20) > 0.55
        )

    def update_pinch_edge(self, attr, ratio, on_thr=0.30, off_thr=0.45):
        """هیسترزیس + لبهٔ پایین‌رونده → یک‌بار شلیک در هر پینچ."""
        latched = getattr(self, attr)
        if latched:
            if ratio > off_thr:
                setattr(self, attr, False)
            return False
        if ratio < on_thr:
            setattr(self, attr, True)
            return True
        return False

    def reset_pinch_latches(self):
        self._pinch_index = False
        self._pinch_middle = False
        self._pinch_ring = False

    def smooth_cursor(self, mapped_x, mapped_y):
        self.history_x.append(mapped_x)
        self.history_y.append(mapped_y)
        avg_x = sum(self.history_x) / len(self.history_x)
        avg_y = sum(self.history_y) / len(self.history_y)

        if not self.cursor_initialized:
            self.prev_x, self.prev_y = avg_x, avg_y
            self.cursor_initialized = True
            return avg_x, avg_y, 0.0

        # پرش‌های بزرگ را آرام بگیر؛ حرکت عادی را نرم و پایدار نگه دار
        raw_dist = math.hypot(avg_x - self.prev_x, avg_y - self.prev_y)
        if raw_dist < 1.5:
            alpha = 0.32
        elif raw_dist < 10:
            alpha = 0.55
        elif raw_dist < 40:
            alpha = 0.70
        elif raw_dist < 120:
            alpha = 0.45
        else:
            alpha = 0.22

        target_x = self.prev_x + (avg_x - self.prev_x) * alpha
        target_y = self.prev_y + (avg_y - self.prev_y) * alpha
        move_distance = math.hypot(target_x - self.prev_x, target_y - self.prev_y)
        return target_x, target_y, move_distance

    def setup_window(self, content_w, content_h):
        # WINDOW_NORMAL تا Maximize/Resize توسط خود OpenCV پایدار بماند
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        target_w = int(min(max(content_w, 900), self.screen_w * 0.75))
        target_h = int(content_h * (target_w / float(content_w)))
        target_h = int(min(target_h, self.screen_h * 0.80))
        cv2.resizeWindow(self.window_name, max(640, target_w), max(400, target_h))
        self._window_ready = True

    def show_frame(self, display):
        if not self._window_ready:
            self.setup_window(display.shape[1], display.shape[0])
        # بدون letterbox دستی؛ تمام‌صفحه/ریسایز را OpenCV مدیریت می‌کند
        try:
            cv2.imshow(self.window_name, display)
        except Exception:
            return
        # اگر کاربر پنجره را بست، حلقه اصلی باید خارج شود
        try:
            if cv2.getWindowProperty(self.window_name, cv2.WND_PROP_VISIBLE) < 1:
                raise SystemExit
        except SystemExit:
            raise
        except Exception:
            pass

    def _detect_screen(self):
        # مانیتور اصلی (نه دسکتاپ مجازی) تا کرسر از دست دور نیفتد
        if platform.system() == "Windows":
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        w, h = pyautogui.size()
        return 0, 0, int(w), int(h)

    def get_font(self, size):
        cached = self._font_cache.get(size)
        if cached is not None:
            return cached
        paths = [
            r"C:\Windows\Fonts\tahoma.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
        font = ImageFont.load_default()
        for path in paths:
            if os.path.exists(path):
                try:
                    font = ImageFont.truetype(path, size)
                    break
                except Exception:
                    continue
        self._font_cache[size] = font
        return font

    def persian_text(self, text):
        cached = self._persian_cache.get(text)
        if cached is not None:
            return cached
        try:
            value = get_display(arabic_reshaper.reshape(text))
        except Exception:
            value = text
        self._persian_cache[text] = value
        return value

    def mark_test(self, key, label):
        self.feedback_text = label
        self.feedback_until = time.time() + 1.2
        if key in self.test_passed:
            self.test_passed[key] = True

    def reset_tests(self):
        self.test_passed = {k: False for k, _, _ in RIGHT_TESTS + LEFT_TESTS}
        self.feedback_text = "Tests reset"
        self.feedback_until = time.time() + 1.0

    def finger_states(self, hand_landmarks):
        wrist = hand_landmarks.landmark[0]
        folded = []
        for tip_idx, pip_idx in [(8, 6), (12, 10), (16, 14), (20, 18)]:
            tip_lm = hand_landmarks.landmark[tip_idx]
            pip_lm = hand_landmarks.landmark[pip_idx]
            dist_tip = math.hypot(tip_lm.x - wrist.x, tip_lm.y - wrist.y)
            dist_pip = math.hypot(pip_lm.x - wrist.x, pip_lm.y - wrist.y)
            folded.append(dist_tip < dist_pip)
        return folded

    def get_coords(self, hand_landmarks, landmark_id):
        lm = hand_landmarks.landmark[landmark_id]
        return int(lm.x * self.cam_w), int(lm.y * self.cam_h)

    def handle_right_hand(self, hand_landmarks):
        status = "Right: tracking"

        index_f, middle_f, ring_f, pinky_f = self.finger_states(hand_landmarks)
        folded = [index_f, middle_f, ring_f, pinky_f]
        folded_count = sum(folded)
        is_scroll = (not index_f) and middle_f and ring_f and (not pinky_f)
        is_fist = folded_count >= 3
        is_closing = (0 < folded_count < 3) and not is_scroll
        open_palm = self.is_open_palm(hand_landmarks, folded)

        prefer_palm = self.dragging
        anchor_x, anchor_y = self.cursor_anchor_point(hand_landmarks, prefer_palm=prefer_palm)
        mapped_x, mapped_y = self.map_to_screen(anchor_x, anchor_y)
        target_x, target_y, move_distance = self.smooth_cursor(mapped_x, mapped_y)
        freeze_movement = False

        if not self.mouse_enabled and not self.test_mode:
            return "Mouse locked"

        if open_palm:
            self.reset_pinch_latches()

        if is_scroll:
            freeze_movement = True
            status = "Scrolling"
            self.mark_test("r_scroll", "Scroll")
            if not self.test_mode and self.last_scroll_y != 0:
                scroll_delta = self.last_scroll_y - mapped_y
                if abs(scroll_delta) > 2.0:
                    try:
                        pyautogui.FAILSAFE = False
                        pyautogui.scroll(int(scroll_delta * 5))
                    except Exception:
                        pass
            self.last_scroll_y = mapped_y
        else:
            self.last_scroll_y = 0

        if is_fist:
            self.open_hold_frames = 0
            self.reset_pinch_latches()
            if not self.dragging:
                self.fist_hold_frames += 1
                if self.fist_hold_frames >= 3:
                    if self.begin_drag():
                        status = "Dragging"
                        self.mark_test("r_drag", "Drag start")
                else:
                    freeze_movement = True
                    status = "Drag arming"
            else:
                status = "Dragging"
        else:
            self.fist_hold_frames = 0
            if self.dragging:
                if folded_count == 0:
                    self.open_hold_frames += 1
                    if self.open_hold_frames >= 2:
                        self.end_drag()
                        self.last_action_time = time.time()
                        status = "Drag ended"
                else:
                    self.open_hold_frames = 0

        if not self.dragging and not is_scroll:
            if is_closing or self.fist_hold_frames > 0:
                freeze_movement = True

        if self.drag_start_grace > 0:
            self.drag_start_grace -= 1
            freeze_movement = True

        target_x, target_y = self.limit_step(target_x, target_y)
        move_distance = math.hypot(target_x - self.prev_x, target_y - self.prev_y)

        if not freeze_movement and move_distance > self.move_deadzone:
            self.mark_test("r_move", "Move cursor")
            if not self.test_mode and self.mouse_enabled:
                final_x, final_y = self.safe_move_to(target_x, target_y)
            else:
                final_x, final_y = self.clamp_screen(target_x, target_y)
            self.prev_x, self.prev_y = final_x, final_y
            status = "Dragging" if self.dragging else "Moving"
        elif not freeze_movement:
            self.prev_x = self.prev_x + (target_x - self.prev_x) * 0.28
            self.prev_y = self.prev_y + (target_y - self.prev_y) * 0.28
            status = "Dragging" if self.dragging else "Right: tracking"

        # پینچ نرمال‌شده: شست+سبابه=کلیک چپ، شست+میانی=دوبل، شست+حلقه=کلیک راست
        if not self.dragging and not is_fist and not is_scroll and not open_palm:
            r_idx = self.pinch_ratio(hand_landmarks, 8)
            r_mid = self.pinch_ratio(hand_landmarks, 12)
            r_ring = self.pinch_ratio(hand_landmarks, 16)
            best_name, _ = min(
                (("index", r_idx), ("middle", r_mid), ("ring", r_ring)),
                key=lambda item: item[1],
            )
            # فقط نزدیک‌ترین انگشت اجازهٔ لبهٔ پینچ دارد؛ بقیه آزاد می‌شوند
            edge_index = self.update_pinch_edge(
                "_pinch_index", r_idx if best_name == "index" else 1.0
            )
            edge_middle = self.update_pinch_edge(
                "_pinch_middle", r_mid if best_name == "middle" else 1.0
            )
            edge_ring = self.update_pinch_edge(
                "_pinch_ring", r_ring if best_name == "ring" else 1.0
            )
            curr_time = time.time()
            if curr_time - self.last_action_time > 0.35:
                try:
                    pyautogui.FAILSAFE = False
                    if edge_index:
                        status = "Left click"
                        self.mark_test("r_click", "Left click")
                        self.last_action_time = curr_time
                        if not self.test_mode:
                            pyautogui.click()
                    elif edge_middle:
                        status = "Double click"
                        self.mark_test("r_double", "Double click")
                        self.last_action_time = curr_time
                        if not self.test_mode:
                            pyautogui.doubleClick()
                    elif edge_ring:
                        status = "Right click"
                        self.mark_test("r_right", "Right click")
                        self.last_action_time = curr_time
                        if not self.test_mode:
                            pyautogui.rightClick()
                except Exception:
                    pass
        elif open_palm or is_fist or is_scroll:
            self.reset_pinch_latches()

        if self.dragging:
            status = "Dragging"
        return status

    def handle_left_hand(self, hand_landmarks):
        status = "Left: ready"

        palm_cy = self.get_coords(hand_landmarks, 9)[1]

        index_f, middle_f, ring_f, pinky_f = self.finger_states(hand_landmarks)
        folded = [index_f, middle_f, ring_f, pinky_f]
        folded_count = sum(folded)

        # دست کاملاً باز → هیچ شورتکاتی نزن
        if self.is_open_palm(hand_landmarks, folded):
            self._left_pinch_index = False
            self._left_pinch_middle = False
            self._left_pinch_ring = False
            self._left_pinch_pinky = False
            return "Left: idle (open)"

        r_idx = self.pinch_ratio(hand_landmarks, 8)
        r_mid = self.pinch_ratio(hand_landmarks, 12)
        r_ring = self.pinch_ratio(hand_landmarks, 16)
        r_pinky = self.pinch_ratio(hand_landmarks, 20)

        is_zoom = (not index_f) and (not middle_f) and (not ring_f) and pinky_f
        is_vol_up = (not index_f) and middle_f and ring_f and pinky_f
        is_vol_down = index_f and middle_f and ring_f and (not pinky_f)
        is_victory = (not index_f) and (not middle_f) and ring_f and pinky_f
        is_alt_tab = (not index_f) and middle_f and ring_f and (not pinky_f)
        is_fist = folded_count >= 4

        best_left, _ = min(
            (("index", r_idx), ("middle", r_mid), ("ring", r_ring), ("pinky", r_pinky)),
            key=lambda item: item[1],
        )
        is_shot = (
            not is_fist
            and best_left == "pinky"
            and self.update_pinch_edge("_left_pinch_pinky", r_pinky)
        )
        is_paste = (
            not is_fist
            and not is_shot
            and best_left == "index"
            and self.update_pinch_edge("_left_pinch_index", r_idx)
        )
        is_cut = (
            not is_fist
            and not is_paste
            and not is_shot
            and best_left == "middle"
            and self.update_pinch_edge("_left_pinch_middle", r_mid)
        )
        is_lock = (
            not is_paste
            and not is_cut
            and not is_shot
            and best_left == "ring"
            and self.update_pinch_edge("_left_pinch_ring", r_ring)
        )
        # آزادسازی پینچ‌های غیرفعال
        if best_left != "index":
            self.update_pinch_edge("_left_pinch_index", 1.0)
        if best_left != "middle":
            self.update_pinch_edge("_left_pinch_middle", 1.0)
        if best_left != "ring":
            self.update_pinch_edge("_left_pinch_ring", 1.0)
        if best_left != "pinky":
            self.update_pinch_edge("_left_pinch_pinky", 1.0)

        if is_zoom:
            status = "Zoom mode"
            self.mark_test("l_zoom", "Zoom")
            if self.last_zoom_y != 0:
                delta = self.last_zoom_y - palm_cy
                if abs(delta) > 8 and time.time() - self.last_left_action_time > 0.35:
                    self.last_left_action_time = time.time()
                    if not self.test_mode:
                        pyautogui.hotkey("ctrl", "+" if delta > 0 else "-")
                    status = "Zoom in" if delta > 0 else "Zoom out"
            self.last_zoom_y = palm_cy
            return status
        self.last_zoom_y = 0

        # کول‌داون بلندتر تا ژست‌های چپ پشت‌سرهم سیستم را قفل/هنگ نکنند
        if time.time() - self.last_left_action_time < 1.0:
            return status

        def fire(key, label, action=None):
            nonlocal status
            status = label
            self.mark_test(key, label)
            self.last_left_action_time = time.time()
            if not self.test_mode and action:
                try:
                    action()
                except Exception:
                    pass

        if is_lock:
            if self.test_mode:
                fire("l_lock", "Lock mouse toggle")
            else:
                self.mouse_enabled = not self.mouse_enabled
                fire("l_lock", "Mouse ON" if self.mouse_enabled else "Mouse OFF")
            return status

        if is_fist:
            fire("l_copy", "Copy", lambda: pyautogui.hotkey("ctrl", "c"))
            return status
        if is_paste:
            fire("l_paste", "Paste", lambda: pyautogui.hotkey("ctrl", "v"))
            return status
        if is_cut:
            fire("l_cut", "Cut", lambda: pyautogui.hotkey("ctrl", "x"))
            return status
        if is_victory:
            fire("l_undo", "Undo", lambda: pyautogui.hotkey("ctrl", "z"))
            return status
        if is_vol_up:
            fire("l_vol_up", "Volume up", lambda: pyautogui.press("volumeup"))
            return status
        if is_vol_down:
            fire("l_vol_down", "Volume down", lambda: pyautogui.press("volumedown"))
            return status
        if is_alt_tab:
            # Alt+Tab گاهی UI ویندوز را سنگین می‌کند؛ فقط با فاصله اجرا شود
            fire("l_alt_tab", "Alt+Tab", lambda: pyautogui.hotkey("alt", "tab"))
            return status
        if is_shot:
            def shot():
                # screenshot کامل می‌تواند هنگ ایجاد کند؛ فقط شورتکات ویندوز
                if platform.system() == "Windows":
                    pyautogui.hotkey("win", "printscreen")
                else:
                    pyautogui.press("printscreen")

            fire("l_shot", "Screenshot", shot)
            return status

        return status

    def draw_checklist(self, draw, items, y, small):
        for key, en, fa in items:
            ok = self.test_passed[key]
            mark = "[OK]" if ok else "[  ]"
            color = (82, 196, 26) if ok else (200, 205, 215)
            draw.text((16, y), f"{mark} {en}", font=small, fill=color)
            draw.text((16, y + 14), self.persian_text(fa), font=small, fill=(125, 135, 150))
            y += 32
        return y

    def draw_panel(self, right_status, left_status, hands_count):
        # کش پنل تا هر فریم PIL/reshape تکرار نشود (علت اصلی افت فریم/هنگ)
        passed_key = tuple(sorted((k, v) for k, v in self.test_passed.items()))
        cache_key = (
            right_status,
            left_status,
            hands_count,
            self.test_mode,
            self.panel_page,
            self.mouse_enabled,
            self.cam_h,
            self.panel_width,
            passed_key if self.test_mode else None,
        )
        if cache_key == self._panel_cache_key and self._panel_cache is not None:
            return self._panel_cache

        panel_h = max(self.cam_h, 420)
        panel = Image.new("RGB", (self.panel_width, panel_h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(18)
        body = self.get_font(13)
        small = self.get_font(11)

        mode = "TEST" if self.test_mode else "LIVE"
        mode_color = (255, 193, 7) if self.test_mode else (82, 196, 26)
        mouse_state = "ON" if self.mouse_enabled else "OFF"
        mouse_color = (82, 196, 26) if self.mouse_enabled else (255, 77, 79)

        draw.text((16, 10), "TWO HAND MOUSE", font=title, fill=(255, 255, 255))
        badge_x1 = self.panel_width - 100
        badge_x2 = self.panel_width - 16
        draw.rounded_rectangle((badge_x1, 12, badge_x2, 36), radius=8, fill=(40, 46, 56))
        draw.text((badge_x1 + 18, 15), mode, font=body, fill=mode_color)

        draw.text((16, 40), f"Hands: {hands_count}/2", font=body, fill=(180, 190, 205))
        draw.text((130, 40), f"Mouse: {mouse_state}", font=body, fill=mouse_color)

        draw.text((16, 64), f"R: {right_status[:34]}", font=small, fill=(140, 200, 255))
        draw.text((16, 82), f"L: {left_status[:34]}", font=small, fill=(255, 190, 120))

        if self.test_mode:
            total = len(RIGHT_TESTS) + len(LEFT_TESTS)
            done = sum(1 for v in self.test_passed.values() if v)
            draw.text((16, 106), f"Test progress: {done}/{total}", font=body, fill=(255, 193, 7))
            draw.text(
                (16, 126),
                self.persian_text("ژست را انجام بده تا تیک بخورد"),
                font=small,
                fill=(160, 170, 180),
            )

            # صفحه ۱ تست راست، صفحه ۲ تست چپ
            if self.panel_page % 2 == 0:
                draw.text((16, 150), "RIGHT HAND TESTS", font=body, fill=(100, 180, 255))
                self.draw_checklist(draw, RIGHT_TESTS, 174, small)
                draw.text((16, panel_h - 52), "N next page | R reset", font=small, fill=(150, 160, 170))
            else:
                draw.text((16, 150), "LEFT HAND TESTS", font=body, fill=(255, 180, 100))
                self.draw_checklist(draw, LEFT_TESTS, 174, small)
                draw.text((16, panel_h - 52), "N next page | R reset", font=small, fill=(150, 160, 170))
        else:
            if self.panel_page % 2 == 0:
                draw.text((16, 110), "RIGHT HAND", font=body, fill=(100, 180, 255))
                guide_r = [
                    ("Move palm", "حرکت مکان‌نما"),
                    ("Thumb + Index", "کلیک چپ"),
                    ("Thumb + Middle", "دوبل‌کلیک"),
                    ("Thumb + Ring", "کلیک راست"),
                    ("Fist 3+", "شروع درگ"),
                    ("Index + Pinky", "اسکرول"),
                ]
                y = 134
                for en, fa in guide_r:
                    draw.text((16, y), en, font=small, fill=(220, 225, 230))
                    draw.text((16, y + 14), self.persian_text(fa), font=small, fill=(130, 140, 155))
                    y += 32
                draw.text((16, panel_h - 52), "N next: left hand guide", font=small, fill=(150, 160, 170))
            else:
                draw.text((16, 110), "LEFT HAND", font=body, fill=(255, 180, 100))
                guide_l = [
                    ("Fist", "کپی"),
                    ("Thumb + Index", "پیست"),
                    ("Thumb + Middle", "برش"),
                    ("Victory", "Undo"),
                    ("Index only / Pinky only", "صدای + / -"),
                    ("Index + Pinky", "تعویض پنجره"),
                    ("3 fingers move", "زوم"),
                    ("Thumb + Ring", "قفل ماوس"),
                    ("Thumb + Pinky", "اسکرین‌شات"),
                ]
                y = 134
                for en, fa in guide_l:
                    draw.text((16, y), en, font=small, fill=(220, 225, 230))
                    draw.text((16, y + 14), self.persian_text(fa), font=small, fill=(130, 140, 155))
                    y += 30
                draw.text((16, panel_h - 52), "N next: right hand guide", font=small, fill=(150, 160, 170))

        draw.text((16, panel_h - 28), "T test | Q/ESC exit", font=small, fill=(255, 255, 255))
        panel_bgr = cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)
        if panel_bgr.shape[0] != self.cam_h:
            panel_bgr = cv2.resize(panel_bgr, (self.panel_width, self.cam_h), interpolation=cv2.INTER_AREA)
        self._panel_cache = panel_bgr
        self._panel_cache_key = cache_key
        return panel_bgr

    def draw_feedback(self, img):
        if time.time() > self.feedback_until or not self.feedback_text:
            return img
        overlay = img.copy()
        top = max(50, int(self.cam_h * 0.14))
        cv2.rectangle(overlay, (16, 16), (self.cam_w - 16, top), (0, 0, 0), -1)
        img = cv2.addWeighted(overlay, 0.55, img, 0.45, 0)
        prefix = "TEST: " if self.test_mode else ""
        scale = max(0.55, min(1.0, self.cam_w / 900))
        cv2.putText(
            img,
            f"{prefix}{self.feedback_text}",
            (28, 16 + int(top * 0.62)),
            cv2.FONT_HERSHEY_SIMPLEX,
            scale,
            (0, 255, 180),
            max(1, int(scale * 2)),
        )
        return img

    def label_hand(self, img, hand_landmarks, label, color):
        wrist = hand_landmarks.landmark[0]
        x = int(wrist.x * self.cam_w)
        y = int(wrist.y * self.cam_h) - 12
        cv2.putText(img, label, (x, max(20, y)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

    def run(self):
        try:
            while self.cap.isOpened():
                try:
                    # بافر قدیمی دوربین را دور بریز تا تأخیر انباشته نشود
                    self.cap.grab()
                    success, img = self.cap.retrieve()
                    if not success:
                        success, img = self.cap.read()
                        if not success:
                            time.sleep(0.01)
                            continue

                    img = cv2.flip(img, 1)
                    self.sync_frame_size(img)
                    self._frame_i += 1

                    # پردازش روی رزولوشن پایین‌تر = کمتر هنگ، landmarkها نرمال‌اند
                    proc_w = max(160, int(self.cam_w * self.process_scale))
                    proc_h = max(120, int(self.cam_h * self.process_scale))
                    small = cv2.resize(img, (proc_w, proc_h), interpolation=cv2.INTER_LINEAR)
                    img_rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                    img_rgb.flags.writeable = False
                    results = self.hands.process(img_rgb)
                    img_rgb.flags.writeable = True

                    right_status = "Waiting for right hand"
                    left_status = "Waiting for left hand"
                    hands_count = 0

                    saw_right = False
                    if results.multi_hand_landmarks and results.multi_handedness:
                        hands_count = len(results.multi_hand_landmarks)
                        for hand_landmarks, handedness in zip(
                            results.multi_hand_landmarks, results.multi_handedness
                        ):
                            labeled = handedness.classification[0].label
                            score = handedness.classification[0].score
                            hand_side = self.resolve_hand_side(hand_landmarks, labeled, score)

                            # رسم اسکلت یکی‌درمیان تا CPU کمتر درگیر شود
                            if self._frame_i % 2 == 0:
                                mp.solutions.drawing_utils.draw_landmarks(
                                    img,
                                    hand_landmarks,
                                    self.mp_hands.HAND_CONNECTIONS,
                                )

                            if hand_side == "Right":
                                saw_right = True
                                self.label_hand(img, hand_landmarks, "RIGHT", (100, 200, 255))
                                right_status = self.handle_right_hand(hand_landmarks)
                            else:
                                self.label_hand(img, hand_landmarks, "LEFT", (100, 180, 255))
                                left_status = self.handle_left_hand(hand_landmarks)

                    if saw_right:
                        self.note_hand_seen()
                    else:
                        self.note_hand_lost()

                    # کادر کنترل (منطقه حساس حرکت موس)
                    cv2.rectangle(
                        img,
                        (self.margin_x, self.margin_y),
                        (self.margin_x + self.box_w, self.margin_y + self.box_h),
                        (70, 90, 110),
                        1,
                    )
                    img = self.draw_feedback(img)
                    panel = self.draw_panel(right_status, left_status, hands_count)
                    display = cv2.hconcat([img, panel])
                    self.show_frame(display)

                    key = cv2.waitKey(1) & 0xFF
                    if key in (27, ord("q"), ord("Q")):
                        break
                    if key in (ord("t"), ord("T")):
                        self.test_mode = not self.test_mode
                        self._panel_cache = None
                        if self.dragging:
                            self.end_drag()
                        self.feedback_text = "TEST MODE ON" if self.test_mode else "LIVE MODE ON"
                        self.feedback_until = time.time() + 1.2
                    if key in (ord("n"), ord("N")):
                        self.panel_page += 1
                        self._panel_cache = None
                    if key in (ord("r"), ord("R")) and self.test_mode:
                        self.reset_tests()
                        self._panel_cache = None
                except SystemExit:
                    break
                except KeyboardInterrupt:
                    raise
                except Exception:
                    if self.dragging:
                        self.end_drag()
                    time.sleep(0.005)
                    continue

        except KeyboardInterrupt:
            pass
        finally:
            if self.dragging:
                self.end_drag()
            try:
                self.hands.close()
            except Exception:
                pass
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Two-hand mode shutting down. Goodbye!")


if __name__ == "__main__":
    if platform.system() == "Linux" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("Error: No display detected. Run under an X11/Wayland desktop session.")
        sys.exit(1)

    TwoHandMouse().run()
