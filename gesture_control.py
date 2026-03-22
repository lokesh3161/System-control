import cv2
import mediapipe as mp
import pyautogui
import math
import time
from pycaw.pycaw import AudioUtilities

# --- Configuration ---
SMOOTHING = 5
SCROLL_SENSITIVITY = 2
CLICK_DELAY = 0.3
PINCH_THRESHOLD = 30

# Initialize Mediapipe
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

screen_width, screen_height = pyautogui.size()
cap = cv2.VideoCapture(0)

# Volume setup
volume = AudioUtilities.GetSpeakers().EndpointVolume
vol_range = volume.GetVolumeRange()
min_vol, max_vol = vol_range[0], vol_range[1]

# State Variables
prev_x, prev_y = 0, 0
prev_scroll_y = 0
last_click_time = 0
is_dragging = False
prev_angle = None

def find_distance(p1, p2):
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

def get_angle(p1, p2):
    return math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))

while True:
    success, img = cap.read()
    if not success: break

    img = cv2.flip(img, 1)
    h, w, c = img.shape
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_img)

    if result.multi_hand_landmarks:
        for handLms in result.multi_hand_landmarks:
            lm_list = []
            for id, lm in enumerate(handLms.landmark):
                x, y = int(lm.x * w), int(lm.y * h)
                lm_list.append((id, x, y))

            # Landmarks
            thumb_tip  = lm_list[4][1:]
            index_tip  = lm_list[8][1:]
            middle_tip = lm_list[12][1:]

            # Screen Coordinates
            screen_x = screen_width / w * index_tip[0]
            screen_y = screen_height / h * index_tip[1]

            # Smoothing
            curr_x = prev_x + (screen_x - prev_x) / SMOOTHING
            curr_y = prev_y + (screen_y - prev_y) / SMOOTHING

            # Distances
            left_pinch  = find_distance(thumb_tip, index_tip)
            right_pinch = find_distance(thumb_tip, middle_tip)

            # Finger States
            index_up  = lm_list[8][2]  < lm_list[6][2]
            middle_up = lm_list[12][2] < lm_list[10][2]
            ring_up   = lm_list[16][2] < lm_list[14][2]
            pinky_up  = lm_list[20][2] < lm_list[18][2]

            # 1. PAUSE GESTURE (Fist)
            is_fist = not index_up and not middle_up and not ring_up and not pinky_up

            # 2. VOLUME KNOB — only index up, thumb spread out (not pinching)
            is_knob = index_up and not middle_up and not ring_up and not pinky_up and left_pinch > PINCH_THRESHOLD

            # 3. SCROLL — only index up, thumb pinching (close)
            is_scroll = index_up and not middle_up and not ring_up and not pinky_up and left_pinch <= PINCH_THRESHOLD

            if is_fist:
                cv2.putText(img, "SYSTEM PAUSED", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)
                if is_dragging:
                    pyautogui.mouseUp()
                    is_dragging = False
                prev_angle = None
                prev_scroll_y = 0

            elif is_knob:
                angle = get_angle(thumb_tip, index_tip)
                if prev_angle is not None:
                    angle_diff = angle - prev_angle
                    if angle_diff > 180: angle_diff -= 360
                    if angle_diff < -180: angle_diff += 360

                    curr_vol = volume.GetMasterVolumeLevel()
                    if angle_diff > 1:
                        volume.SetMasterVolumeLevel(min(curr_vol + 0.5, max_vol), None)
                    elif angle_diff < -1:
                        volume.SetMasterVolumeLevel(max(curr_vol - 0.5, min_vol), None)

                prev_angle = angle
                prev_scroll_y = 0

                # Draw knob circle between thumb and index
                cx = (thumb_tip[0] + index_tip[0]) // 2
                cy = (thumb_tip[1] + index_tip[1]) // 2
                cv2.circle(img, (cx, cy), int(left_pinch / 2), (0, 255, 0), 2)
                vol_percent = int((volume.GetMasterVolumeLevel() - min_vol) / (max_vol - min_vol) * 100)
                cv2.putText(img, f"VOL: {vol_percent}%", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

            elif is_scroll:
                if prev_scroll_y != 0:
                    scroll_diff = index_tip[1] - prev_scroll_y
                    pyautogui.scroll(-int(scroll_diff * SCROLL_SENSITIVITY))
                prev_scroll_y = index_tip[1]
                prev_angle = None
                cv2.putText(img, "SCROLLING", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,165,0), 2)

            else:
                prev_scroll_y = 0
                prev_angle = None

                # DRAG & MOVE
                if left_pinch < PINCH_THRESHOLD:
                    if not is_dragging:
                        pyautogui.mouseDown()
                        is_dragging = True
                    pyautogui.moveTo(curr_x, curr_y)
                    cv2.putText(img, "DRAGGING", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,255), 2)
                else:
                    if is_dragging:
                        pyautogui.mouseUp()
                        is_dragging = False

                    pyautogui.moveTo(curr_x, curr_y)

                    # CLICK LOGIC
                    current_time = time.time()
                    if current_time - last_click_time > CLICK_DELAY:
                        if right_pinch < PINCH_THRESHOLD:
                            pyautogui.rightClick()
                            last_click_time = current_time
                            cv2.putText(img, "RIGHT CLICK", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 2)

                prev_x, prev_y = curr_x, curr_y

            mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)

    cv2.imshow("Advanced Gesture Control", img)
    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()
