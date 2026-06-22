import cv2
import numpy as np
import mediapipe as mp

# ----------------------------
# This script helps you find
# YOUR perfect pinch distance
# ----------------------------

CAM_INDEX = 0
FRAME_W, FRAME_H = 640, 480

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

    # Store min pinch distances seen
    min_pinch_index  = 999
    min_pinch_middle = 999
    normal_index     = 999
    normal_middle    = 999

    print("=" * 60)
    print("  🎯 AirMouse Calibration Tool")
    print("=" * 60)
    print("  1. First: Hold your hand OPEN naturally")
    print("  2. Then:  PINCH thumb+index as close as you can")
    print("  3. Then:  PINCH thumb+middle as close as you can")
    print("  Watch the numbers on screen!")
    print("  Press Q to quit and see recommended settings")
    print("=" * 60)

    while True:
        ok, frame = cap.read()
        if not ok:
            continue

        frame = cv2.flip(frame, 1)
        rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res   = hands.process(rgb)

        if res.multi_hand_landmarks:
            hand_lms = res.multi_hand_landmarks[0]
            mp_draw.draw_landmarks(
                frame, hand_lms, mp_hands.HAND_CONNECTIONS
            )

            lm_list = []
            for lm in hand_lms.landmark:
                cx = int(lm.x * FRAME_W)
                cy = int(lm.y * FRAME_H)
                lm_list.append((cx, cy))

            thumb_tip  = lm_list[4]
            index_tip  = lm_list[8]
            middle_tip = lm_list[12]

            # Draw key points
            cv2.circle(frame, thumb_tip,  12, (255, 0,   0),   cv2.FILLED)
            cv2.circle(frame, index_tip,  12, (0,   0,   255), cv2.FILLED)
            cv2.circle(frame, middle_tip, 12, (0,   255, 0),   cv2.FILLED)

            # Current distances
            pinch_index  = dist(thumb_tip, index_tip)
            pinch_middle = dist(thumb_tip, middle_tip)

            f = fingers_up(lm_list)

            # Track minimum pinch distances
            if pinch_index < min_pinch_index:
                min_pinch_index = pinch_index

            if pinch_middle < min_pinch_middle:
                min_pinch_middle = pinch_middle

            # Track normal open hand distances
            if f == [0, 1, 0, 0, 0] or f == [1, 1, 0, 0, 0]:
                if pinch_index < normal_index:
                    normal_index = pinch_index
                if pinch_middle < normal_middle:
                    normal_middle = pinch_middle

            # Draw line between thumb and index
            cv2.line(frame, thumb_tip, index_tip,  (0, 0,   255), 2)
            cv2.line(frame, thumb_tip, middle_tip, (0, 255, 0),   2)

            # Background panel
            cv2.rectangle(frame, (0, 50), (FRAME_W, 280), (30, 30, 30), cv2.FILLED)

            # Current values
            cv2.putText(frame, "=== CURRENT ===",
                (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.putText(frame, f"Thumb-Index  dist: {pinch_index}",
                (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 100, 255), 2)

            cv2.putText(frame, f"Thumb-Middle dist: {pinch_middle}",
                (10, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 100), 2)

            # Min values seen
            cv2.putText(frame, "=== MIN SEEN (your pinch) ===",
                (10, 175), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255,255,255), 2)

            cv2.putText(frame, f"Min Index  pinch: {min_pinch_index}",
                (10, 205), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 100, 255), 2)

            cv2.putText(frame, f"Min Middle pinch: {min_pinch_middle}",
                (10, 235), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 100), 2)

            # Fingers state
            cv2.putText(frame,
                f"Fingers: T={f[0]} I={f[1]} M={f[2]} R={f[3]} P={f[4]}",
                (10, 265),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

            # Instructions
            cv2.putText(frame, "PINCH thumb+index now!",
                (10, FRAME_H - 40),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(frame, "Q = quit and see settings",
                (10, FRAME_H - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow("AirMouse Calibration", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

    # Calculate recommended thresholds
    recommended_click  = min_pinch_index  + 15
    recommended_right  = min_pinch_middle + 15
    recommended_drag   = min_pinch_index  + 10

    print("\n" + "=" * 60)
    print("  🎯 YOUR RECOMMENDED SETTINGS")
    print("=" * 60)
    print(f"  Min pinch index  : {min_pinch_index}")
    print(f"  Min pinch middle : {min_pinch_middle}")
    print()
    print("  Copy these values into airmouse_windows.py:")
    print()
    print(f"  PINCH_CLICK_DIST = {recommended_click}")
    print(f"  PINCH_RIGHT_DIST = {recommended_right}")
    print(f"  DRAG_DIST        = {recommended_drag}")
    print("=" * 60)

if __name__ == "__main__":
    main()