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
        self.hands = self.mp_hands.Hands(
            max_num_hands=2,
            min_detection_confidence=0.75,
            min_tracking_confidence=0.75,
        )

        self.screen_x, self.screen_y, self.screen_w, self.screen_h = self._detect_screen()
        self.screen_ratio = self.screen_w / self.screen_h

        self.smoothening = 6
        self.prev_x, self.prev_y = 0, 0
        self.history_x = deque(maxlen=2)
        self.history_y = deque(maxlen=2)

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
        self.panel_page = 0  # 0=guide, 1=right tests, 2=left tests

        self.panel_width = 400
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

        ix, iy = self.get_coords(hand_landmarks, 8)
        mx, my = self.get_coords(hand_landmarks, 12)
        rx, ry = self.get_coords(hand_landmarks, 16)
        tx, ty = self.get_coords(hand_landmarks, 4)
        palm_cx, palm_cy = self.get_coords(hand_landmarks, 9)

        index_f, middle_f, ring_f, pinky_f = self.finger_states(hand_landmarks)
        folded_count = sum([index_f, middle_f, ring_f, pinky_f])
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
        freeze_movement = False

        if not self.mouse_enabled and not self.test_mode:
            return "Mouse locked"

        if is_scroll:
            freeze_movement = True
            status = "Scrolling"
            self.mark_test("r_scroll", "Scroll")
            if not self.test_mode and self.last_scroll_y != 0:
                scroll_delta = self.last_scroll_y - mapped_y
                if abs(scroll_delta) > 2.0:
                    pyautogui.scroll(int(scroll_delta * 5))
            self.last_scroll_y = mapped_y
        else:
            self.last_scroll_y = 0

        if is_fist and not self.dragging:
            self.dragging = True
            status = "Dragging"
            self.mark_test("r_drag", "Drag start")
            if not self.test_mode:
                pyautogui.mouseDown()
        elif self.dragging and folded_count == 0:
            self.dragging = False
            self.last_action_time = time.time()
            status = "Drag ended"
            if not self.test_mode:
                pyautogui.mouseUp()

        if not self.dragging and not is_scroll:
            if is_closing:
                freeze_movement = True
            elif dist_single < 50 or dist_double < 50 or dist_right < 65:
                freeze_movement = True

        if not freeze_movement and move_distance > 5.0:
            self.mark_test("r_move", "Move cursor")
            final_x = max(self.screen_x, min(self.screen_x + self.screen_w, target_x))
            final_y = max(self.screen_y, min(self.screen_y + self.screen_h, target_y))
            if not self.test_mode and self.mouse_enabled:
                pyautogui.moveTo(final_x, final_y)
            self.prev_x, self.prev_y = final_x, final_y
            status = "Moving"

        if not self.dragging and not is_fist and not is_scroll:
            curr_time = time.time()
            if curr_time - self.last_action_time > 0.4:
                if dist_single < 30:
                    status = "Left click"
                    self.mark_test("r_click", "Left click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.click()
                elif dist_double < 30:
                    status = "Double click"
                    self.mark_test("r_double", "Double click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.doubleClick()
                elif dist_right < 45:
                    status = "Right click"
                    self.mark_test("r_right", "Right click")
                    self.last_action_time = curr_time
                    if not self.test_mode:
                        pyautogui.rightClick()

        if self.dragging:
            status = "Dragging"
        return status

    def handle_left_hand(self, hand_landmarks):
        status = "Left: ready"

        ix, iy = self.get_coords(hand_landmarks, 8)
        mx, my = self.get_coords(hand_landmarks, 12)
        rx, ry = self.get_coords(hand_landmarks, 16)
        tx, ty = self.get_coords(hand_landmarks, 4)
        px, py = self.get_coords(hand_landmarks, 20)
        palm_cy = self.get_coords(hand_landmarks, 9)[1]

        index_f, middle_f, ring_f, pinky_f = self.finger_states(hand_landmarks)
        folded_count = sum([index_f, middle_f, ring_f, pinky_f])

        dist_paste = math.hypot(tx - ix, ty - iy)
        dist_cut = math.hypot(tx - mx, ty - my)
        dist_lock = math.hypot(tx - rx, ty - ry)
        dist_shot = math.hypot(tx - px, ty - py)

        is_zoom = (not index_f) and (not middle_f) and (not ring_f) and pinky_f
        is_vol_up = (not index_f) and middle_f and ring_f and pinky_f
        is_vol_down = index_f and middle_f and ring_f and (not pinky_f)
        is_victory = (not index_f) and (not middle_f) and ring_f and pinky_f
        is_alt_tab = (not index_f) and middle_f and ring_f and (not pinky_f)
        is_fist = folded_count >= 4
        is_shot = dist_shot < 40
        is_paste = dist_paste < 35 and not is_fist and not is_shot
        is_cut = dist_cut < 35 and not is_fist and not is_paste and not is_shot
        is_lock = dist_lock < 40 and not is_paste and not is_cut and not is_shot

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

        if time.time() - self.last_left_action_time < 0.7:
            return status

        def fire(key, label, action=None):
            nonlocal status
            status = label
            self.mark_test(key, label)
            self.last_left_action_time = time.time()
            if not self.test_mode and action:
                action()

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
            fire("l_alt_tab", "Alt+Tab", lambda: pyautogui.hotkey("alt", "tab"))
            return status
        if is_shot:
            def shot():
                if platform.system() == "Windows":
                    pyautogui.hotkey("win", "printscreen")
                else:
                    path = os.path.join(
                        os.path.expanduser("~"),
                        f"hand_mouse_shot_{int(time.time())}.png",
                    )
                    pyautogui.screenshot(path)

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
        panel = Image.new("RGB", (self.panel_width, self.cam_h), (22, 26, 32))
        draw = ImageDraw.Draw(panel)
        title = self.get_font(18)
        body = self.get_font(13)
        small = self.get_font(11)

        mode = "TEST" if self.test_mode else "LIVE"
        mode_color = (255, 193, 7) if self.test_mode else (82, 196, 26)
        mouse_state = "ON" if self.mouse_enabled else "OFF"
        mouse_color = (82, 196, 26) if self.mouse_enabled else (255, 77, 79)

        draw.text((16, 10), "TWO HAND MOUSE", font=title, fill=(255, 255, 255))
        draw.rounded_rectangle((300, 12, 384, 36), radius=8, fill=(40, 46, 56))
        draw.text((318, 15), mode, font=body, fill=mode_color)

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
                draw.text((16, self.cam_h - 52), "N next page | R reset", font=small, fill=(150, 160, 170))
            else:
                draw.text((16, 150), "LEFT HAND TESTS", font=body, fill=(255, 180, 100))
                self.draw_checklist(draw, LEFT_TESTS, 174, small)
                draw.text((16, self.cam_h - 52), "N next page | R reset", font=small, fill=(150, 160, 170))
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
                draw.text((16, self.cam_h - 52), "N next: left hand guide", font=small, fill=(150, 160, 170))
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
                draw.text((16, self.cam_h - 52), "N next: right hand guide", font=small, fill=(150, 160, 170))

        draw.text((16, self.cam_h - 28), "T test | Q/ESC exit", font=small, fill=(255, 255, 255))
        return cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)

    def draw_feedback(self, img):
        if time.time() > self.feedback_until or not self.feedback_text:
            return img
        overlay = img.copy()
        cv2.rectangle(overlay, (20, 20), (self.cam_w - 20, 90), (0, 0, 0), -1)
        img = cv2.addWeighted(overlay, 0.55, img, 0.45, 0)
        prefix = "TEST: " if self.test_mode else ""
        cv2.putText(
            img,
            f"{prefix}{self.feedback_text}",
            (36, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 180),
            2,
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
                success, img = self.cap.read()
                if not success:
                    continue

                img = cv2.flip(img, 1)
                img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                results = self.hands.process(img_rgb)

                right_status = "Waiting for right hand"
                left_status = "Waiting for left hand"
                hands_count = 0

                if results.multi_hand_landmarks and results.multi_handedness:
                    hands_count = len(results.multi_hand_landmarks)
                    for hand_landmarks, handedness in zip(
                        results.multi_hand_landmarks, results.multi_handedness
                    ):
                        label = handedness.classification[0].label
                        mirrored = "Right" if label == "Left" else "Left"

                        mp.solutions.drawing_utils.draw_landmarks(
                            img,
                            hand_landmarks,
                            self.mp_hands.HAND_CONNECTIONS,
                        )

                        if mirrored == "Right":
                            self.label_hand(img, hand_landmarks, "RIGHT", (100, 200, 255))
                            right_status = self.handle_right_hand(hand_landmarks)
                        else:
                            self.label_hand(img, hand_landmarks, "LEFT", (100, 180, 255))
                            left_status = self.handle_left_hand(hand_landmarks)

                cv2.rectangle(
                    img,
                    (self.margin_x, self.margin_y),
                    (self.margin_x + self.box_w, self.margin_y + self.box_h),
                    (70, 70, 70),
                    1,
                )
                img = self.draw_feedback(img)
                panel = self.draw_panel(right_status, left_status, hands_count)
                display = cv2.hconcat([img, panel])
                cv2.imshow("Two Hand Mouse Camera", display)

                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q"), ord("Q")):
                    break
                if key in (ord("t"), ord("T")):
                    self.test_mode = not self.test_mode
                    if self.dragging:
                        pyautogui.mouseUp()
                        self.dragging = False
                    self.feedback_text = "TEST MODE ON" if self.test_mode else "LIVE MODE ON"
                    self.feedback_until = time.time() + 1.2
                if key in (ord("n"), ord("N")):
                    self.panel_page += 1
                if key in (ord("r"), ord("R")) and self.test_mode:
                    self.reset_tests()

        except KeyboardInterrupt:
            pass
        finally:
            if self.dragging:
                pyautogui.mouseUp()
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Two-hand mode shutting down. Goodbye!")


if __name__ == "__main__":
    if platform.system() == "Linux" and not os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY"):
        print("Error: No display detected. Run under an X11/Wayland desktop session.")
        sys.exit(1)

    TwoHandMouse().run()
