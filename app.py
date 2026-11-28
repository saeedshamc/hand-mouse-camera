import cv2
import mediapipe as mp
import pyautogui
import math
import time
import ctypes
import os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display


class InvisibleMouse:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            max_num_hands=1,
            min_detection_confidence=0.8,
            min_tracking_confidence=0.8
        )

        try:
            user32 = ctypes.windll.user32
            self.screen_x = user32.GetSystemMetrics(76)
            self.screen_y = user32.GetSystemMetrics(77)
            self.screen_w = user32.GetSystemMetrics(78)
            self.screen_h = user32.GetSystemMetrics(79)
            if self.screen_w == 0 or self.screen_h == 0:
                raise Exception("Fallback")
        except:
            self.screen_w, self.screen_h = pyautogui.size()
            self.screen_x, self.screen_y = 0, 0

        self.screen_ratio = self.screen_w / self.screen_h

        self.smoothening = 6
        self.prev_x, self.prev_y = 0, 0

        self.history_x = deque(maxlen=2)
        self.history_y = deque(maxlen=2)

        self.last_action_time = 0
        self.dragging = False

        self.last_scroll_y = 0
        self.panel_width = 360

        self.cap = cv2.VideoCapture(0)
        self.cam_w, self.cam_h = 640, 480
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

    def get_font(self, size):
        font_paths = [
            r"C:\Windows\Fonts\tahoma.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        for font_path in font_paths:
            if os.path.exists(font_path):
                return ImageFont.truetype(font_path, size)
        return ImageFont.load_default()

    def persian_text(self, text):
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)

    def draw_panel(self, status):
        panel = Image.new("RGB", (self.panel_width, self.cam_h), (28, 32, 38))
        draw = ImageDraw.Draw(panel)
        title_font = self.get_font(22)
        text_font = self.get_font(16)
        small_font = self.get_font(14)

        draw.text((24, 18), "HAND MOUSE", font=title_font, fill=(255, 255, 255))
        draw.text((24, 48), "ENGLISH / PERSIAN", font=small_font, fill=(160, 170, 185))

        status_color = (82, 196, 26) if status != "Waiting for hand" else (255, 193, 7)
        draw.text((24, 82), "Status / وضعيت:", font=text_font, fill=(180, 190, 205))
        draw.text((24, 112), status, font=text_font, fill=status_color)

        sections = [
            ("Move palm", "كف دست را حرکت بده"),
            ("Index + thumb", "اشاره + شست: کلیک"),
            ("Middle + thumb", "میانه + شست: دوبل‌کلیک"),
            ("Ring + thumb", "حلقه + شست: کلیک راست"),
            ("Close 3+ fingers", "بستن ۳ انگشت: شروع کشیدن"),
            ("Open hand", "باز کردن دست: پایان کشیدن"),
            ("Index + pinky up", "اشاره و صورتی بالا: اسکرول"),
        ]

        y = 155
        for english, persian in sections:
            draw.text((24, y), english, font=small_font, fill=(235, 238, 242))
            draw.text(
                (24, y + 19),
                self.persian_text(persian),
                font=small_font,
                fill=(155, 165, 180),
            )
            y += 45

        draw.text((24, 455), "Q / ESC  Exit", font=small_font, fill=(255, 255, 255))
        panel_bgr = cv2.cvtColor(np.array(panel), cv2.COLOR_RGB2BGR)
        return panel_bgr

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

                        is_fist = (folded_count >= 3)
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

                        if is_scroll:
                            freeze_movement = True
                            status = "Scrolling / اسکرول"
                            if self.last_scroll_y != 0:
                                scroll_delta = self.last_scroll_y - mapped_y
                                if abs(scroll_delta) > 2.0:
                                    pyautogui.scroll(int(scroll_delta * 5))
                            self.last_scroll_y = mapped_y
                        else:
                            self.last_scroll_y = 0

                        if is_fist and not self.dragging:
                            pyautogui.mouseDown()
                            self.dragging = True
                            status = "Dragging / کشیدن"
                            print("[*] Drag STARTED")

                        elif self.dragging and folded_count == 0:
                            pyautogui.mouseUp()
                            self.dragging = False
                            self.last_action_time = time.time()
                            print("[*] Drag ENDED")

                        if not self.dragging and not is_scroll:
                            if is_closing:
                                freeze_movement = True
                            elif dist_single < 50 or dist_double < 50 or dist_right < 65:
                                freeze_movement = True

                        if not freeze_movement and move_distance > 5.0:
                            final_x = max(self.screen_x, min(self.screen_x + self.screen_w, target_x))
                            final_y = max(self.screen_y, min(self.screen_y + self.screen_h, target_y))
                            pyautogui.moveTo(final_x, final_y)
                            self.prev_x, self.prev_y = final_x, final_y

                        if not self.dragging and not is_fist and not is_scroll:
                            curr_time = time.time()
                            if curr_time - self.last_action_time > 0.4:
                                if dist_single < 30:
                                    pyautogui.click()
                                    status = "Left click / کلیک"
                                    print("[*] Single Click")
                                    self.last_action_time = curr_time
                                elif dist_double < 30:
                                    pyautogui.doubleClick()
                                    status = "Double click / دوبل‌کلیک"
                                    print("[*] Double Click")
                                    self.last_action_time = curr_time
                                elif dist_right < 45:
                                    pyautogui.rightClick()
                                    status = "Right click / کلیک راست"
                                    print("[*] Right Click")
                                    self.last_action_time = curr_time

                        if status == "Waiting for hand":
                            status = "Tracking hand / ردیابی دست"

                panel = self.draw_panel(status)
                display = cv2.hconcat([img, panel])
                cv2.imshow("Hand Mouse Camera", display)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q"), ord("Q")):
                    break

        except KeyboardInterrupt:
            pass
        finally:
            if self.dragging:
                pyautogui.mouseUp()
            self.cap.release()
            cv2.destroyAllWindows()
            print("\n[-] Shutting down. Goodbye!")

if __name__ == "__main__":
    app = InvisibleMouse()
    app.run()