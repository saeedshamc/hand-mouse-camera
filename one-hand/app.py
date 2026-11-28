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


GESTURE_TESTS = [
    ("move", "Move palm", "حرکت کف دست"),
    ("click", "Thumb + Index", "کلیک چپ"),
    ("double", "Thumb + Middle", "دوبل‌کلیک"),
    ("right", "Thumb + Ring", "کلیک راست"),
    ("drag", "Fist 3+ fingers", "شروع کشیدن"),
    ("drag_end", "Open hand", "پایان کشیدن"),
    ("scroll", "Index + Pinky up", "اسکرول"),
]


class InvisibleMouse:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.8,
        )

        self.screen_x, self.screen_y, self.screen_w, self.screen_h = self._detect_screen()
        self.screen_ratio = self.screen_w / self.screen_h

        self.smoothening = 6
        self.prev_x, self.prev_y = 0, 0
        self.history_x = deque(maxlen=2)
        self.history_y = deque(maxlen=2)

        self.last_action_time = 0
        self.dragging = False
        self.last_scroll_y = 0
        self.test_mode = False
        self.test_passed = {key: False for key, _, _ in GESTURE_TESTS}
        self.last_detected = "Waiting for hand"
        self.feedback_until = 0
        self.feedback_text = ""

        self.panel_width = 380
        self.cam_w, self.cam_h = 640, 480

        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.cam_w)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.cam_h)
        self.cap.set(cv2.CAP_PROP_FPS, 60)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.margin_x = 120
        self.box_w = self.cam_w - (2 * self.margin_x)
        self.box_h = int(self.box_w / self.screen_ratio)
        self.margin_y = int((self.cam_h - self.box_h) / 2)

        pyautogui.FAILSAFE = False
        pyautogui.PAUSE = 0

    def _detect_screen(self):
        if platform.system() == "Windows":
            try:
                user32 = ctypes.windll.user32
                sx = user32.GetSystemMetrics(76)
                sy = user32.GetSystemMetrics(77)
                sw = user32.GetSystemMetrics(78)
                sh = user32.GetSystemMetrics(79)
                if sw > 0 and sh > 0:
                    return sx, sy, sw, sh
            except Exception:
                pass
        w, h = pyautogui.size()
        return 0, 0, w, h

    def get_font(self, size):
        paths = [
            r"C:\Windows\Fonts\tahoma.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
        for path in paths:
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
        return ImageFont.load_default()

    def persian_text(self, text):
        return get_display(arabic_reshaper.reshape(text))

    def mark_test(self, key, label_en):
        self.last_detected = label_en
        self.feedback_text = label_en
        self.feedback_until = time.time() + 1.2
        if key in self.test_passed:
            self.test_passed[key] = True

    def reset_tests(self):
        self.test_passed = {key: False for key, _, _ in GESTURE_TESTS}
        self.feedback_text = "Tests reset"
        self.feedback_until = time.time() + 1.0

    def draw_panel(self, status):
        panel = Image.new("RGB", (self.panel_width, self.cam_h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(20)
        body = self.get_font(14)
        small = self.get_font(12)

        mode = "TEST" if self.test_mode else "LIVE"
        mode_color = (255, 193, 7) if self.test_mode else (82, 196, 26)

        draw.text((18, 12), "HAND MOUSE", font=title, fill=(255, 255, 255))
        draw.text((18, 40), "One hand control", font=small, fill=(150, 160, 175))
        draw.rounded_rectangle((250, 14, 360, 40), radius=8, fill=(40, 46, 56))
        draw.text((268, 18), mode, font=body, fill=mode_color)

        draw.text((18, 64), "Status", font=small, fill=(140, 150, 165))
        draw.text((18, 82), status[:36], font=body, fill=(230, 235, 240))

        if self.test_mode:
            draw.text((18, 112), "Gesture test checklist", font=body, fill=(255, 193, 7))
            draw.text(
                (18, 134),
                self.persian_text("ژست را انجام بده تا تیک بخورد"),
                font=small,
                fill=(170, 175, 185),
            )
            y = 158
            done = sum(1 for v in self.test_passed.values() if v)
            draw.text(
                (18, y),
                f"Progress: {done}/{len(GESTURE_TESTS)}",
                font=small,
                fill=(180, 190, 205),
            )
            y += 22
            for key, en, fa in GESTURE_TESTS:
                ok = self.test_passed[key]
                mark = "[OK]" if ok else "[  ]"
                color = (82, 196, 26) if ok else (200, 205, 215)
                draw.text((18, y), f"{mark} {en}", font=small, fill=color)
                draw.text((18, y + 15), self.persian_text(fa), font=small, fill=(130, 140, 155))
                y += 36
            draw.text((18, self.cam_h - 52), "R = reset tests", font=small, fill=(160, 170, 180))
        else:
            draw.text((18, 112), "How it works", font=body, fill=(100, 180, 255))
            y = 138
            guide = [
                ("Move palm", "حرکت مکان‌نما"),
                ("Thumb + Index", "کلیک چپ"),
                ("Thumb + Middle", "دوبل‌کلیک"),
                ("Thumb + Ring", "کلیک راست"),
                ("Close 3+ fingers", "شروع درگ"),
                ("Open hand", "پایان درگ"),
                ("Index + Pinky up", "اسکرول عمودی"),
            ]
            for en, fa in guide:
                draw.text((18, y), en, font=small, fill=(225, 230, 235))
                draw.text((18, y + 16), self.persian_text(fa), font=small, fill=(140, 150, 160))
                y += 38

        draw.text((18, self.cam_h - 28), "T test | Q/ESC exit", font=small, fill=(255, 255, 255))
        return cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)

    def draw_feedback(self, img):
        if time.time() > self.feedback_until or not self.feedback_text:
            return img
        overlay = img.copy()
        cv2.rectangle(overlay, (20, 20), (self.cam_w - 20, 90), (0, 0, 0), -1)
        img = cv2.addWeighted(overlay, 0.55, img, 0.45, 0)
        label = f"TEST: {self.feedback_text}" if self.test_mode else self.feedback_text
        cv2.putText(img, label, (36, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 180), 2)
        return img

    def process_hand(self, hand_landmarks):
        wrist = hand_landmarks.landmark[0]

        def get_coords(landmark_id):
            lm = hand_landmarks.landmark[landmark_id]
            return int(lm.x * self.cam_w), int(lm.y * self.cam_h)

        ix, iy = get_coords(8)
        mx, my = get_coords(12)
        rx, ry = get_coords(16)
        tx, ty = get_coords(4)
        palm_cx, palm_cy = get_coords(9)

        fingers_folded = []
        for tip_idx, pip_idx in [(8, 6), (12, 10), (16, 14), (20, 18)]:
            tip_lm = hand_landmarks.landmark[tip_idx]
            pip_lm = hand_landmarks.landmark[pip_idx]
            dist_tip = math.hypot(tip_lm.x - wrist.x, tip_lm.y - wrist.y)
            dist_pip = math.hypot(pip_lm.x - wrist.x, pip_lm.y - wrist.y)
            fingers_folded.append(dist_tip < dist_pip)

        index_f, middle_f, ring_f, pinky_f = fingers_folded
        folded_count = sum(fingers_folded)
        is_scroll = (not index_f) and middle_f and ring_f and (not pinky_f)
        is_fist = folded_count >= 3
        is_closing = (0 < folded_count < 3) and not is_scroll

        mapped_x = int((palm_cx - self.margin_x) / self.box_w * self.screen_w) + self.screen_x
        mapped_y = int((palm_cy - self.margin_y) / self.box_h * self.screen_h) + self.screen_y

        self.history_x.append(mapped_x)
        self.history_y.append(mapped_y)
        avg_x = sum(self.history_x) / len(self.history_x)
        avg_y = sum(self.history_y) / len(self.history_y)
        target_x = self.prev_x + (avg_x - self.prev_x) / self.smoothening
        target_y = self.prev_y + (avg_y - self.prev_y) / self.smoothening
        move_distance = math.hypot(target_x - self.prev_x, target_y - self.prev_y)

        dist_single = math.hypot(tx - ix, ty - iy)
        dist_double = math.hypot(tx - mx, ty - my)
        dist_right = math.hypot(tx - rx, ty - ry)

        status = "Tracking hand"
        freeze_movement = False

        if is_scroll:
            freeze_movement = True
            status = "Scrolling"
            self.mark_test("scroll", "Scroll")
            if not self.test_mode:
                if self.last_scroll_y != 0:
                    scroll_delta = self.last_scroll_y - mapped_y
                    if abs(scroll_delta) > 2.0:
                        pyautogui.scroll(int(scroll_delta * 5))
                self.last_scroll_y = mapped_y
            else:
                self.last_scroll_y = mapped_y
        else:
            self.last_scroll_y = 0

        if is_fist and not self.dragging:
            self.dragging = True
            status = "Dragging"
            self.mark_test("drag", "Drag start")
            if not self.test_mode:
                pyautogui.mouseDown()
        elif self.dragging and folded_count == 0:
            self.dragging = False
            self.last_action_time = time.time()
            status = "Drag ended"
            self.mark_test("drag_end", "Drag end")
            if not self.test_mode:
                pyautogui.mouseUp()

        if not self.dragging and not is_scroll:
            if is_closing:
                freeze_movement = True
            elif dist_single < 50 or dist_double < 50 or dist_right < 65:
                freeze_movement = True

        if not freeze_movement and move_distance > 5.0:
            self.mark_test("move", "Move cursor")
            final_x = max(self.screen_x, min(self.screen_x + self.screen_w, target_x))
            final_y = max(self.screen_y, min(self.screen_y + self.screen_h, target_y))
            if not self.test_mode:
                pyautogui.moveTo(final_x, final_y)
            self.prev_x, self.prev_y = final_x, final_y
            status = "Moving"

        if not self.dragging and not is_fist and not is_scroll:
            curr_time = time.time()
            if curr_time - self.last_action_time > 0.4:
                if dist_single < 30:
                    status = "Left click"
                    self.mark_test("click", "Left click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.click()
                elif dist_double < 30:
                    status = "Double click"
                    self.mark_test("double", "Double click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.doubleClick()
                elif dist_right < 45:
                    status = "Right click"
                    self.mark_test("right", "Right click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.rightClick()

        if self.dragging:
            status = "Dragging"

        return status

    def run(self):
        try:
            while self.cap.isOpened():
                success, img = self.cap.read()
                if not success:
                    continue

                img = cv2.flip(img, 1)
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                results = self.hands.process(img_rgb)
                status = "Waiting for hand"

                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        mp.solutions.drawing_utils.draw_landmarks(
                            img,
                            hand_landmarks,
                            self.mp_hands.HAND_CONNECTIONS,
                        )
                        status = self.process_hand(hand_landmarks)

                cv2.rectangle(
                    img,
                    (self.margin_x, self.margin_y),
                    (self.margin_x + self.box_w, self.margin_y + self.box_h),
                    (70, 70, 70),
                    1,
                )
                img = self.draw_feedback(img)
                panel = self.draw_panel(status)
                display = cv2.hconcat([img, panel])
                cv2.imshow("Hand Mouse Camera", display)

                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q"), ord("Q")):
                    break
                if key in (ord("t"), ord("T")):
                    self.test_mode = not self.test_mode
                    if self.dragging:
                        if not self.test_mode:
                            pass
                        else:
                            pyautogui.mouseUp()
                        self.dragging = False
                    self.feedback_text = "TEST MODE ON" if self.test_mode else "LIVE MODE ON"
                    self.feedback_until = time.time() + 1.2
                if key in (ord("r"), ord("R")) and self.test_mode:
                    self.reset_tests()

        except KeyboardInterrupt:
            pass
        finally:
            if self.dragging:
                pyautogui.mouseUp()
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Shutting down. Goodbye!")


if __name__ == "__main__":
    if platform.system() == "Linux" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("Error: No display detected. Run under an X11/Wayland desktop session.")
        sys.exit(1)

    InvisibleMouse().run()
