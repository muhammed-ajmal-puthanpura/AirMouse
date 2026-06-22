import cv2
import time
import numpy as np
import mediapipe as mp
from pynput.mouse import Controller, Button

# ----------------------------
# Config
# ----------------------------
CAM_INDEX = 0
FRAME_W, FRAME_H = 640, 480

MARGIN_X = 100
MARGIN_Y = 80

SMOOTHING = 7

# Click thresholds
PINCH_CLICK_DIST = 25
PINCH_RIGHT_DIST = 17
DRAG_DIST        = 20

# Scroll
SCROLL_SENS  = 25
SCROLL_SPEED = 4

# Drag
DRAG_DIST    = 35
DRAG_HOLD    = 0.6   # seconds to hold pinch before drag starts

# Debounce
CLICK_COOLDOWN        = 0.35
RIGHT_CLICK_COOLDOWN  = 0.45
DOUBLE_CLICK_COOLDOWN = 0.4

mouse = Controller()

# Screen size
try:
    import pyautogui
    SCREEN_W, SCREEN_H = pyautogui.size()
except Exception:
    SCREEN_W, SCREEN_H = 1920, 1080

print(f"🖥️  Screen: {SCREEN_W} x {SCREEN_H}")

# ----------------------------
# Helpers
# ----------------------------
def dist(p1, p2):
    return int(np.hypot(p1[0] - p2[0], p1[1] - p2[1]))


def fingers_up(lm):
    fingers = [0, 0, 0, 0, 0]
    fingers[0] = 1 if lm[4][0] > lm[3][0] else 0
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]
    for i in range(4):
        fingers[i + 1] = 1 if lm[tips[i]][1] < lm[pips[i]][1] else 0
    return fingers


def draw_status_bar(frame, gesture, fps):
    # Background bar
    cv2.rectangle(frame, (0, 0), (FRAME_W, 50), (30, 30, 30), cv2.FILLED)

    # FPS
    cv2.putText(
        frame, f"FPS:{int(fps)}",
        (10, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2
    )

    # Gesture name
    cv2.putText(
        frame, gesture,
        (120, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2
    )

    # Quit hint
    cv2.putText(
        frame, "Q=Quit",
        (FRAME_W - 110, 35),
        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 2
    )


def draw_legend(frame):
    legend = [
        ("Index up",       "Move cursor",   (0, 255, 0)),
        ("Thumb+Index",    "Left Click",    (0, 200, 255)),
        ("Thumb+Middle",   "Right Click",   (0, 150, 255)),
        ("Hold Pinch",     "Drag & Drop",   (255, 150, 0)),
        ("2 Fingers up",   "Scroll",        (255, 255, 0)),
        ("Ring+Pinky up",  "Double Click",  (200, 0, 255)),
        ("Fist",           "Stop/Idle",     (100, 100, 100)),
    ]
    x_start = FRAME_W - 230
    y_start = 60
    cv2.rectangle(
        frame,
        (x_start - 5, y_start - 5),
        (FRAME_W - 5, y_start + len(legend) * 22 + 5),
        (30, 30, 30),
        cv2.FILLED
    )
    for i, (gesture, action, color) in enumerate(legend):
        y = y_start + i * 22
        cv2.putText(
            frame, f"{gesture}: {action}",
            (x_start, y + 16),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1
        )


# ----------------------------
# Main
# ----------------------------
def main():
    cap = cv2.VideoCapture(CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)

    mp_hands = mp.solutions.hands
    mp_draw  = mp.solutions.drawing_utils

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.6
    )

    prev_screen_x     = 0
    prev_screen_y     = 0
    last_click_time   = 0
    last_right_time   = 0
    last_double_time  = 0
    prev_scroll_y     = None

    # Drag state
    is_dragging       = False
    pinch_start_time  = None

    gesture_label     = "No Hand"
    p_time            = time.time()

    print("=" * 60)
    print("  🚀 AirMouse Phase 6 - Full Feature Mode!")
    print("=" * 60)
    print("  Gestures:")
    print("  ✋ Index up       → Move cursor")
    print("  🤏 Thumb+Index   → Left Click")
    print("  🤏 Thumb+Middle  → Right Click")
    print("  ✌️  2 Fingers up  → Scroll")
    print("  👊 Hold Pinch    → Drag & Drop")
    print("  🖐️  Ring+Pinky   → Double Click")
    print("  ✊ Fist          → Idle/Stop")
    print("=" * 60)
    print("  Press Q on camera window to quit")
    print("=" * 60)

    while True:
        ok, frame = cap.read()
        if not ok:
            continue

        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res   = hands.process(rgb)

        gesture_label = "No Hand"

        if res.multi_hand_landmarks:
            hand_lms = res.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(
                frame, hand_lms, mp_hands.HAND_CONNECTIONS
            )

            # Build landmark list
            lm_list = []
            for lm in hand_lms.landmark:
                cx = int(lm.x * FRAME_W)
                cy = int(lm.y * FRAME_H)
                lm_list.append((cx, cy))

            thumb_tip  = lm_list[4]
            index_tip  = lm_list[8]
            middle_tip = lm_list[12]
            ring_tip   = lm_list[16]
            pinky_tip  = lm_list[20]

            # Draw key points
            cv2.circle(frame, thumb_tip,  10, (255, 0,   0),   cv2.FILLED)
            cv2.circle(frame, index_tip,  10, (0,   0,   255), cv2.FILLED)
            cv2.circle(frame, middle_tip, 10, (0,   255, 0),   cv2.FILLED)

            f = fingers_up(lm_list)
            pinch_d = dist(thumb_tip, index_tip)
            right_d = dist(thumb_tip, middle_tip)

            # ─────────────────────────────────
            # MOVE CURSOR
            # index only up → [0,1,0,0,0] or [1,1,0,0,0]
            # ─────────────────────────────────
            if (f[1] == 1 and f[2] == 0 and
                    f[3] == 0 and f[4] == 0):

                gesture_label = "MOVE"

                x = np.clip(index_tip[0], MARGIN_X, FRAME_W - MARGIN_X)
                y = np.clip(index_tip[1], MARGIN_Y, FRAME_H - MARGIN_Y)

                screen_x = np.interp(
                    x,
                    [MARGIN_X, FRAME_W - MARGIN_X],
                    [0, SCREEN_W]
                )
                screen_y = np.interp(
                    y,
                    [MARGIN_Y, FRAME_H - MARGIN_Y],
                    [0, SCREEN_H]
                )

                curr_x = prev_screen_x + (screen_x - prev_screen_x) / SMOOTHING
                curr_y = prev_screen_y + (screen_y - prev_screen_y) / SMOOTHING
                prev_screen_x, prev_screen_y = curr_x, curr_y

                if not is_dragging:
                    mouse.position = (int(curr_x), int(curr_y))

                prev_scroll_y  = None
                pinch_start_time = None

            # ─────────────────────────────────
            # DRAG AND DROP
            # Hold thumb+index pinch for 0.6s
            # ─────────────────────────────────
            elif pinch_d < DRAG_DIST:
                if pinch_start_time is None:
                    pinch_start_time = time.time()

                hold_duration = time.time() - pinch_start_time

                if hold_duration >= DRAG_HOLD and not is_dragging:
                    # Start drag
                    mouse.press(Button.left)
                    is_dragging = True
                    gesture_label = "DRAG START"

                elif is_dragging:
                    # Continue dragging - move with index finger
                    x = np.clip(index_tip[0], MARGIN_X, FRAME_W - MARGIN_X)
                    y = np.clip(index_tip[1], MARGIN_Y, FRAME_H - MARGIN_Y)

                    screen_x = np.interp(
                        x,
                        [MARGIN_X, FRAME_W - MARGIN_X],
                        [0, SCREEN_W]
                    )
                    screen_y = np.interp(
                        y,
                        [MARGIN_Y, FRAME_H - MARGIN_Y],
                        [0, SCREEN_H]
                    )

                    curr_x = prev_screen_x + (screen_x - prev_screen_x) / SMOOTHING
                    curr_y = prev_screen_y + (screen_y - prev_screen_y) / SMOOTHING
                    prev_screen_x, prev_screen_y = curr_x, curr_y

                    mouse.position = (int(curr_x), int(curr_y))
                    gesture_label  = "DRAGGING"

                elif hold_duration < DRAG_HOLD:
                    gesture_label = f"HOLD {hold_duration:.1f}s"

            else:
                # Pinch released - stop drag
                if is_dragging:
                    mouse.release(Button.left)
                    is_dragging      = False
                    gesture_label    = "DROP"
                pinch_start_time = None

            # ─────────────────────────────────
            # LEFT CLICK
            # Quick thumb+index pinch (not dragging)
            # ─────────────────────────────────
            if (pinch_d < PINCH_CLICK_DIST and
                    not is_dragging and
                    pinch_start_time is not None and
                    (time.time() - pinch_start_time) < DRAG_HOLD and
                    (time.time() - last_click_time) > CLICK_COOLDOWN):

                mouse.click(Button.left, 1)
                last_click_time = time.time()
                gesture_label   = "LEFT CLICK"

            # ─────────────────────────────────
            # RIGHT CLICK
            # Thumb + middle pinch
            # ─────────────────────────────────
            if (right_d < PINCH_RIGHT_DIST and
                    (time.time() - last_right_time) > RIGHT_CLICK_COOLDOWN):

                mouse.click(Button.right, 1)
                last_right_time = time.time()
                gesture_label   = "RIGHT CLICK"

            # ─────────────────────────────────
            # DOUBLE CLICK
            # Ring + Pinky up
            # ─────────────────────────────────
            if (f[3] == 1 and f[4] == 1 and
                    f[1] == 0 and f[2] == 0 and
                    (time.time() - last_double_time) > DOUBLE_CLICK_COOLDOWN):

                mouse.click(Button.left, 2)
                last_double_time = time.time()
                gesture_label    = "DOUBLE CLICK"

            # ─────────────────────────────────
            # SCROLL
            # Index + middle up, move hand up/down
            # ─────────────────────────────────
            if (f[1] == 1 and f[2] == 1 and
                    f[3] == 0 and f[4] == 0):

                gesture_label = "SCROLL"

                if prev_scroll_y is None:
                    prev_scroll_y = index_tip[1]

                dy = prev_scroll_y - index_tip[1]

                if abs(dy) > SCROLL_SENS:
                    steps = int(dy / SCROLL_SENS) * SCROLL_SPEED
                    mouse.scroll(0, steps)
                    prev_scroll_y = index_tip[1]

            # ─────────────────────────────────
            # FIST = IDLE (do nothing)
            # ─────────────────────────────────
            if f == [0, 0, 0, 0, 0]:
                gesture_label = "IDLE"
                if is_dragging:
                    mouse.release(Button.left)
                    is_dragging = False

            # Show pinch distances
            cv2.putText(
                frame,
                f"Pinch(L):{pinch_d} Pinch(R):{right_d}",
                (10, FRAME_H - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (200, 200, 200), 1
            )

        # Active zone box
        cv2.rectangle(
            frame,
            (MARGIN_X, MARGIN_Y),
            (FRAME_W - MARGIN_X, FRAME_H - MARGIN_Y),
            (0, 255, 255), 2
        )

        # FPS
        c_time = time.time()
        fps    = 1 / (c_time - p_time) if (c_time - p_time) > 0 else 0
        p_time = c_time

        # Draw UI
        draw_status_bar(frame, gesture_label, fps)
        draw_legend(frame)

        cv2.imshow("AirMouse - Full Feature", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Cleanup
    if is_dragging:
        mouse.release(Button.left)
    cap.release()
    cv2.destroyAllWindows()
    print("✅ AirMouse Stopped!")


if __name__ == "__main__":
    main()