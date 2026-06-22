import tkinter as tk
from tkinter import ttk, messagebox
import threading
import cv2
import time
import numpy as np
import mediapipe as mp
from pynput.mouse import Controller, Button
import json
import os

# ----------------------------
# Config File
# ----------------------------
CONFIG_FILE = "airmouse_config.json"

DEFAULT_CONFIG = {
    "smoothing"         : 7,
    "pinch_click_dist"  : 35,
    "pinch_right_dist"  : 40,
    "drag_dist"         : 35,
    "drag_hold"         : 0.6,
    "scroll_sens"       : 25,
    "scroll_speed"      : 4,
    "margin_x"          : 100,
    "margin_y"          : 80,
    "cam_index"         : 0,
    "detection_conf"    : 0.7,
    "tracking_conf"     : 0.6,
}

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return DEFAULT_CONFIG.copy()

def save_config(cfg):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=4)
    print("✅ Config saved!")

# ----------------------------
# AirMouse Engine
# ----------------------------
class AirMouseEngine:
    def __init__(self, config, status_callback, gesture_callback):
        self.config           = config
        self.status_callback  = status_callback
        self.gesture_callback = gesture_callback
        self.running          = False
        self.thread           = None
        self.mouse            = Controller()

        try:
            import pyautogui
            self.screen_w, self.screen_h = pyautogui.size()
        except:
            self.screen_w, self.screen_h = 1920, 1080

    def dist(self, p1, p2):
        return int(np.hypot(p1[0] - p2[0], p1[1] - p2[1]))

    def fingers_up(self, lm):
        fingers = [0, 0, 0, 0, 0]
        fingers[0] = 1 if lm[4][0] > lm[3][0] else 0
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]
        for i in range(4):
            fingers[i + 1] = 1 if lm[tips[i]][1] < lm[pips[i]][1] else 0
        return fingers

    def start(self):
        self.running = True
        self.thread  = threading.Thread(
            target=self._run,
            daemon=True
        )
        self.thread.start()

    def stop(self):
        self.running = False

    def _run(self):
        cfg = self.config

        FRAME_W = 640
        FRAME_H = 480

        cap = cv2.VideoCapture(cfg["cam_index"])
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,  FRAME_W)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)

        mp_hands = mp.solutions.hands
        mp_draw  = mp.solutions.drawing_utils

        hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=cfg["detection_conf"],
            min_tracking_confidence=cfg["tracking_conf"]
        )

        prev_x            = 0
        prev_y            = 0
        last_click        = 0
        last_right        = 0
        last_double       = 0
        prev_scroll_y     = None
        is_dragging       = False
        pinch_start_time  = None
        p_time            = time.time()
        window_positioned = False

        self.status_callback("🟢 Running")

        while self.running:
            ok, frame = cap.read()
            if not ok:
                continue

            frame = cv2.flip(frame, 1)
            rgb   = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            res   = hands.process(rgb)

            gesture = "No Hand"

            MARGIN_X = cfg["margin_x"]
            MARGIN_Y = cfg["margin_y"]
            SMOOTH   = cfg["smoothing"]

            if res.multi_hand_landmarks:
                hand_lms = res.multi_hand_landmarks[0]
                mp_draw.draw_landmarks(
                    frame, hand_lms, mp_hands.HAND_CONNECTIONS
                )

                lm_list = []
                for lm in hand_lms.landmark:
                    lm_list.append((
                        int(lm.x * FRAME_W),
                        int(lm.y * FRAME_H)
                    ))

                thumb  = lm_list[4]
                index  = lm_list[8]
                middle = lm_list[12]

                cv2.circle(frame, thumb,  10, (255, 0,   0),   cv2.FILLED)
                cv2.circle(frame, index,  10, (0,   0,   255), cv2.FILLED)
                cv2.circle(frame, middle, 10, (0,   255, 0),   cv2.FILLED)

                f       = self.fingers_up(lm_list)
                p_index = self.dist(thumb, index)
                p_mid   = self.dist(thumb, middle)

                # ─────────────────────────────
                # MOVE CURSOR
                # ─────────────────────────────
                if f[1] == 1 and f[2] == 0 and f[3] == 0 and f[4] == 0:
                    gesture = "MOVE ☝️"
                    x = np.clip(index[0], MARGIN_X, FRAME_W - MARGIN_X)
                    y = np.clip(index[1], MARGIN_Y, FRAME_H - MARGIN_Y)
                    sx = np.interp(
                        x,
                        [MARGIN_X, FRAME_W - MARGIN_X],
                        [0, self.screen_w]
                    )
                    sy = np.interp(
                        y,
                        [MARGIN_Y, FRAME_H - MARGIN_Y],
                        [0, self.screen_h]
                    )
                    cx = prev_x + (sx - prev_x) / SMOOTH
                    cy = prev_y + (sy - prev_y) / SMOOTH
                    prev_x, prev_y = cx, cy
                    if not is_dragging:
                        self.mouse.position = (int(cx), int(cy))
                    prev_scroll_y    = None
                    pinch_start_time = None

                # ─────────────────────────────
                # DRAG AND DROP
                # ─────────────────────────────
                elif p_index < cfg["drag_dist"]:
                    if pinch_start_time is None:
                        pinch_start_time = time.time()
                    hold = time.time() - pinch_start_time

                    if hold >= cfg["drag_hold"] and not is_dragging:
                        self.mouse.press(Button.left)
                        is_dragging = True
                        gesture     = "DRAG START 🟡"

                    elif is_dragging:
                        x  = np.clip(index[0], MARGIN_X, FRAME_W - MARGIN_X)
                        y  = np.clip(index[1], MARGIN_Y, FRAME_H - MARGIN_Y)
                        sx = np.interp(
                            x,
                            [MARGIN_X, FRAME_W - MARGIN_X],
                            [0, self.screen_w]
                        )
                        sy = np.interp(
                            y,
                            [MARGIN_Y, FRAME_H - MARGIN_Y],
                            [0, self.screen_h]
                        )
                        cx = prev_x + (sx - prev_x) / SMOOTH
                        cy = prev_y + (sy - prev_y) / SMOOTH
                        prev_x, prev_y = cx, cy
                        self.mouse.position = (int(cx), int(cy))
                        gesture = "DRAGGING 🟠"
                    else:
                        gesture = f"HOLD {hold:.1f}s ⏳"

                else:
                    if is_dragging:
                        self.mouse.release(Button.left)
                        is_dragging = False
                        gesture     = "DROP ✅"
                    pinch_start_time = None

                # ─────────────────────────────
                # LEFT CLICK
                # ─────────────────────────────
                if (p_index < cfg["pinch_click_dist"] and
                        not is_dragging and
                        pinch_start_time is not None and
                        (time.time() - pinch_start_time) < cfg["drag_hold"] and
                        (time.time() - last_click) > 0.35):
                    self.mouse.click(Button.left, 1)
                    last_click = time.time()
                    gesture    = "LEFT CLICK 👆"

                # ─────────────────────────────
                # RIGHT CLICK
                # ─────────────────────────────
                if (p_mid < cfg["pinch_right_dist"] and
                        (time.time() - last_right) > 0.45):
                    self.mouse.click(Button.right, 1)
                    last_right = time.time()
                    gesture    = "RIGHT CLICK 👆"

                # ─────────────────────────────
                # DOUBLE CLICK
                # ─────────────────────────────
                if (f[3] == 1 and f[4] == 1 and
                        f[1] == 0 and f[2] == 0 and
                        (time.time() - last_double) > 0.4):
                    self.mouse.click(Button.left, 2)
                    last_double = time.time()
                    gesture     = "DOUBLE CLICK 👆👆"

                # ─────────────────────────────
                # SCROLL
                # ─────────────────────────────
                if f[1] == 1 and f[2] == 1 and f[3] == 0 and f[4] == 0:
                    gesture = "SCROLL 🔄"
                    if prev_scroll_y is None:
                        prev_scroll_y = index[1]
                    dy = prev_scroll_y - index[1]
                    if abs(dy) > cfg["scroll_sens"]:
                        steps = int(dy / cfg["scroll_sens"]) * cfg["scroll_speed"]
                        self.mouse.scroll(0, steps)
                        prev_scroll_y = index[1]

                # ─────────────────────────────
                # FIST = IDLE
                # ─────────────────────────────
                if f == [0, 0, 0, 0, 0]:
                    gesture = "IDLE ✊"
                    if is_dragging:
                        self.mouse.release(Button.left)
                        is_dragging = False

                # Show pinch distances on frame
                cv2.putText(
                    frame,
                    f"L:{p_index} R:{p_mid}",
                    (10, FRAME_H - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55, (200, 200, 200), 1
                )

            # ─────────────────────────────────
            # UI OVERLAY ON CAMERA
            # ─────────────────────────────────

            # Active zone box
            cv2.rectangle(
                frame,
                (cfg["margin_x"], cfg["margin_y"]),
                (FRAME_W - cfg["margin_x"], FRAME_H - cfg["margin_y"]),
                (0, 255, 255), 2
            )

            # FPS
            c_time = time.time()
            fps    = 1 / (c_time - p_time) if (c_time - p_time) > 0 else 0
            p_time = c_time

            # Status bar on camera
            cv2.rectangle(frame, (0, 0), (FRAME_W, 50), (30, 30, 30), cv2.FILLED)
            cv2.putText(
                frame, f"FPS:{int(fps)}",
                (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2
            )
            cv2.putText(
                frame, gesture,
                (130, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
            )
            cv2.putText(
                frame, "Q=Quit",
                (FRAME_W - 100, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1
            )

            # Gesture legend on camera
            legend = [
                "Index up = Move",
                "Thumb+Index = Click",
                "Thumb+Middle = Right",
                "2 Fingers = Scroll",
                "Hold Pinch = Drag",
                "Ring+Pinky = DblClick",
                "Fist = Idle"
            ]
            for i, text in enumerate(legend):
                cv2.putText(
                    frame, text,
                    (FRAME_W - 220, 70 + i * 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.4, (150, 150, 150), 1
                )

            # Update GUI gesture label
            self.gesture_callback(gesture)

            # ─────────────────────────────────
            # SHOW CAMERA - ALWAYS ON TOP
            # ─────────────────────────────────

            # Resize for smaller window
            small_frame = cv2.resize(frame, (420, 320))
            cv2.imshow("AirMouse - Camera", small_frame)

            # Always on top
            cv2.setWindowProperty(
                "AirMouse - Camera",
                cv2.WND_PROP_TOPMOST,
                1
            )

            # Position at bottom-right (only once)
            if not window_positioned:
                cv2.moveWindow(
                    "AirMouse - Camera",
                    self.screen_w - 440,
                    self.screen_h - 380
                )
                window_positioned = True

            if cv2.waitKey(1) & 0xFF == ord('q'):
                self.running = False
                break

        # Cleanup
        if is_dragging:
            self.mouse.release(Button.left)

        cap.release()
        cv2.destroyAllWindows()
        self.status_callback("🔴 Stopped")

# ----------------------------
# GUI
# ----------------------------
class AirMouseGUI:
    def __init__(self, root):
        self.root   = root
        self.root.title("🖱️ AirMouse Control Panel")
        self.root.geometry("520x750")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2e")

        self.config = load_config()
        self.engine = None
        self.vars   = {}

        self._build_ui()

    def _build_ui(self):
        # ─────────────────────────────
        # TITLE
        # ─────────────────────────────
        title_frame = tk.Frame(self.root, bg="#1e1e2e")
        title_frame.pack(fill="x", pady=(15, 0))

        tk.Label(
            title_frame,
            text="🖱️  AirMouse Control Panel",
            bg="#1e1e2e", fg="#cba6f7",
            font=("Segoe UI", 16, "bold")
        ).pack()

        tk.Label(
            title_frame,
            text="Gesture-Based Virtual Mouse System",
            bg="#1e1e2e", fg="#6c7086",
            font=("Segoe UI", 10)
        ).pack()

        # ─────────────────────────────
        # STATUS BAR
        # ─────────────────────────────
        self.status_frame = tk.Frame(
            self.root, bg="#313244", pady=8
        )
        self.status_frame.pack(fill="x", padx=20, pady=10)

        self.status_label = tk.Label(
            self.status_frame,
            text="🔴 Stopped",
            bg="#313244", fg="#f38ba8",
            font=("Segoe UI", 12, "bold")
        )
        self.status_label.pack(side="left", padx=10)

        self.gesture_label = tk.Label(
            self.status_frame,
            text="Gesture: --",
            bg="#313244", fg="#a6e3a1",
            font=("Segoe UI", 11)
        )
        self.gesture_label.pack(side="right", padx=10)

        # ─────────────────────────────
        # START / STOP BUTTONS
        # ─────────────────────────────
        btn_frame = tk.Frame(self.root, bg="#1e1e2e")
        btn_frame.pack(pady=5)

        self.start_btn = tk.Button(
            btn_frame,
            text="▶  START",
            bg="#a6e3a1", fg="#1e1e2e",
            font=("Segoe UI", 12, "bold"),
            width=12, height=1,
            relief="flat", cursor="hand2",
            command=self.start_engine
        )
        self.start_btn.grid(row=0, column=0, padx=10)

        self.stop_btn = tk.Button(
            btn_frame,
            text="⏹  STOP",
            bg="#f38ba8", fg="#1e1e2e",
            font=("Segoe UI", 12, "bold"),
            width=12, height=1,
            relief="flat", cursor="hand2",
            command=self.stop_engine,
            state="disabled"
        )
        self.stop_btn.grid(row=0, column=1, padx=10)

        # ─────────────────────────────
        # SETTINGS AREA (Scrollable)
        # ─────────────────────────────
        canvas = tk.Canvas(
            self.root, bg="#1e1e2e",
            highlightthickness=0, height=350
        )
        scrollbar = ttk.Scrollbar(
            self.root, orient="vertical",
            command=canvas.yview
        )
        self.settings_frame = tk.Frame(canvas, bg="#1e1e2e")

        self.settings_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.create_window(
            (0, 0), window=self.settings_frame, anchor="nw",
            width=470
        )
        canvas.configure(yscrollcommand=scrollbar.set)

        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(
                int(-1 * (event.delta / 120)), "units"
            )
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        canvas.pack(
            side="left", fill="both",
            expand=True, padx=(20, 0), pady=5
        )
        scrollbar.pack(side="right", fill="y", padx=(0, 20), pady=5)

        self._build_settings()

        # ─────────────────────────────
        # SAVE / RESET BUTTONS
        # ─────────────────────────────
        bottom = tk.Frame(self.root, bg="#1e1e2e")
        bottom.pack(pady=5)

        tk.Button(
            bottom,
            text="💾 Save Settings",
            bg="#89b4fa", fg="#1e1e2e",
            font=("Segoe UI", 10, "bold"),
            width=15, relief="flat",
            cursor="hand2",
            command=self.save_settings
        ).grid(row=0, column=0, padx=5)

        tk.Button(
            bottom,
            text="🔄 Reset Defaults",
            bg="#fab387", fg="#1e1e2e",
            font=("Segoe UI", 10, "bold"),
            width=15, relief="flat",
            cursor="hand2",
            command=self.reset_defaults
        ).grid(row=0, column=1, padx=5)

        tk.Button(
            bottom,
            text="🎯 Calibrate",
            bg="#f9e2af", fg="#1e1e2e",
            font=("Segoe UI", 10, "bold"),
            width=15, relief="flat",
            cursor="hand2",
            command=self.open_calibration
        ).grid(row=0, column=2, padx=5)

        # ─────────────────────────────
        # GESTURE LEGEND
        # ─────────────────────────────
        self._build_legend()

    def _section(self, text):
        tk.Label(
            self.settings_frame,
            text=text,
            bg="#1e1e2e", fg="#89b4fa",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", pady=(10, 2), padx=5)

    def _slider(self, parent, label, key, from_, to, resolution=1):
        frame = tk.Frame(parent, bg="#313244", pady=5, padx=10)
        frame.pack(fill="x", pady=3, padx=5)

        top = tk.Frame(frame, bg="#313244")
        top.pack(fill="x")

        tk.Label(
            top, text=label,
            bg="#313244", fg="#cdd6f4",
            font=("Segoe UI", 10)
        ).pack(side="left")

        val_label = tk.Label(
            top, text=str(self.config[key]),
            bg="#313244", fg="#cba6f7",
            font=("Segoe UI", 10, "bold"),
            width=5
        )
        val_label.pack(side="right")

        var = tk.DoubleVar(value=self.config[key])
        self.vars[key] = var

        slider = ttk.Scale(
            frame,
            from_=from_, to=to,
            variable=var,
            orient="horizontal",
            command=lambda v, k=key, vl=val_label: self._on_slider(v, k, vl)
        )
        slider.pack(fill="x", pady=3)

    def _on_slider(self, value, key, val_label):
        if key in ["detection_conf", "tracking_conf", "drag_hold"]:
            val = round(float(value), 2)
        else:
            val = int(round(float(value)))
        self.config[key] = val
        val_label.config(text=str(val))

    def _build_settings(self):
        self._section("🖱️ Mouse Movement")
        self._slider(
            self.settings_frame,
            "Smoothing (higher = smoother)",
            "smoothing", 1, 20
        )

        self._section("👆 Click Detection")
        self._slider(
            self.settings_frame,
            "Left Click Distance",
            "pinch_click_dist", 10, 100
        )
        self._slider(
            self.settings_frame,
            "Right Click Distance",
            "pinch_right_dist", 10, 100
        )
        self._slider(
            self.settings_frame,
            "Drag Start Distance",
            "drag_dist", 10, 100
        )
        self._slider(
            self.settings_frame,
            "Drag Hold Time (sec)",
            "drag_hold", 0.2, 2.0, 0.1
        )

        self._section("🔄 Scroll Settings")
        self._slider(
            self.settings_frame,
            "Scroll Sensitivity",
            "scroll_sens", 5, 80
        )
        self._slider(
            self.settings_frame,
            "Scroll Speed",
            "scroll_speed", 1, 20
        )

        self._section("📷 Camera Settings")
        self._slider(
            self.settings_frame,
            "Detection Confidence",
            "detection_conf", 0.1, 1.0, 0.05
        )
        self._slider(
            self.settings_frame,
            "Tracking Confidence",
            "tracking_conf", 0.1, 1.0, 0.05
        )
        self._slider(
            self.settings_frame,
            "Camera Index",
            "cam_index", 0, 3, 1
        )

        self._section("📐 Active Zone")
        self._slider(
            self.settings_frame,
            "Margin X",
            "margin_x", 0, 200
        )
        self._slider(
            self.settings_frame,
            "Margin Y",
            "margin_y", 0, 200
        )

    def _build_legend(self):
        legend_frame = tk.Frame(self.root, bg="#313244", pady=8)
        legend_frame.pack(fill="x", padx=20, pady=(5, 10))

        tk.Label(
            legend_frame,
            text="📖 Gesture Guide",
            bg="#313244", fg="#89b4fa",
            font=("Segoe UI", 10, "bold")
        ).pack()

        gestures = [
            ("☝️ Index up",        "Move Cursor"),
            ("🤏 Thumb+Index",     "Left Click"),
            ("🤏 Thumb+Middle",    "Right Click"),
            ("✌️ 2 Fingers up",    "Scroll"),
            ("🤏 Hold Pinch",      "Drag & Drop"),
            ("💍 Ring+Pinky up",   "Double Click"),
            ("✊ Fist",            "Idle / Stop"),
        ]

        grid = tk.Frame(legend_frame, bg="#313244")
        grid.pack(pady=5)

        for i, (g, a) in enumerate(gestures):
            row = i // 2
            col = (i % 2) * 2

            tk.Label(
                grid, text=f"{g} → {a}",
                bg="#313244", fg="#cdd6f4",
                font=("Segoe UI", 9)
            ).grid(row=row, column=col, sticky="w", padx=10, pady=1)

    # ─────────────────────────────
    # CALLBACKS
    # ─────────────────────────────
    def update_status(self, status):
        self.root.after(0, lambda: self.status_label.config(
            text=status,
            fg="#a6e3a1" if "Running" in status else "#f38ba8"
        ))

    def update_gesture(self, gesture):
        self.root.after(0, lambda: self.gesture_label.config(
            text=f"Gesture: {gesture}"
        ))

    # ─────────────────────────────
    # ENGINE CONTROL
    # ─────────────────────────────
    def start_engine(self):
        if self.engine and self.engine.running:
            return

        self.engine = AirMouseEngine(
            config=self.config,
            status_callback=self.update_status,
            gesture_callback=self.update_gesture
        )
        self.engine.start()

        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.update_status("🟢 Running")

    def stop_engine(self):
        if self.engine:
            self.engine.stop()
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.update_status("🔴 Stopped")

    # ─────────────────────────────
    # SETTINGS
    # ─────────────────────────────
    def save_settings(self):
        save_config(self.config)
        messagebox.showinfo(
            "Saved",
            "✅ Settings saved successfully!\n"
            "Changes will apply on next Start."
        )

    def reset_defaults(self):
        self.config = DEFAULT_CONFIG.copy()
        for key, var in self.vars.items():
            var.set(self.config[key])
        messagebox.showinfo(
            "Reset",
            "🔄 Settings reset to defaults!"
        )

    def open_calibration(self):
        messagebox.showinfo(
            "Calibrate",
            "🎯 Calibration Tool\n\n"
            "Run calibrate.py separately:\n"
            "   py calibrate.py\n\n"
            "It will show your pinch distances\n"
            "and recommend threshold values."
        )

    def on_close(self):
        if self.engine:
            self.engine.stop()
            time.sleep(0.5)
        self.root.destroy()

# ----------------------------
# RUN
# ----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app  = AirMouseGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)

    # Center window on screen
    root.update_idletasks()
    w = root.winfo_width()
    h = root.winfo_height()
    x = (root.winfo_screenwidth()  // 2) - (w // 2)
    y = (root.winfo_screenheight() // 2) - (h // 2)
    root.geometry(f"+{x}+{y}")

    root.mainloop()