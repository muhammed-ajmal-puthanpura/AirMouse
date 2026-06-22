# 🖱️ AirMouse

### Gesture-Based Virtual Mouse System

![Python](https://img.shields.io/badge/Python-3.8-blue?style=for-the-badge\&logo=python)
![OpenCV](https://img.shields.io/badge/OpenCV-4.13-green?style=for-the-badge\&logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10-orange?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey?style=for-the-badge\&logo=windows)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

> Control your computer mouse using hand gestures — no physical mouse needed!

---

# 📌 Table of Contents

* [Overview](#-overview)
* [Features](#-features)
* [Gestures](#-gestures)
* [Tech Stack](#-tech-stack)
* [Project Structure](#-project-structure)
* [Installation](#-installation)
* [Usage](#-usage)
* [Configuration](#-configuration)
* [Calibration](#-calibration)
* [Contributing](#-contributing)
* [Future Scope](#-future-scope)
* [License](#-license)
* [Author](#-author)
* [Acknowledgements](#-acknowledgements)

---

# 🔍 Overview

**AirMouse** is a software-based virtual mouse system that allows users to control their computer cursor using hand gestures detected through a standard webcam.

The application leverages **MediaPipe** for real-time hand landmark detection, **OpenCV** for video processing, and **pynput** for system mouse control. It provides a fully touchless interaction experience without requiring any specialized hardware.

Simply launch the application, show your hand to the webcam, and control your computer with intuitive gestures.

---

# ✨ Features

* ☝️ **Cursor Movement** — Move cursor with index finger
* 🤏 **Left Click** — Pinch thumb and index finger
* 🤏 **Right Click** — Pinch thumb and middle finger
* 👆👆 **Double Click** — Raise ring and pinky fingers
* 🔄 **Scroll Control** — Raise index and middle fingers and move hand vertically
* 🟠 **Drag & Drop** — Hold pinch gesture for 0.6 seconds
* ✊ **Idle Mode** — Make a fist to disable actions temporarily
* 🎚️ **GUI Control Panel** — Adjust settings in real time
* 💾 **Persistent Configuration** — Save settings automatically using JSON
* 🎯 **Calibration Tool** — Tune gesture thresholds for different hand sizes
* 📌 **Always-On-Top Camera Window**
* 🎨 **Modern Dark-Themed Interface**
* ⚡ **Real-Time Gesture Recognition**

---

# 🤌 Gestures

| Gesture                 | Action       | How To Perform                           |
| ----------------------- | ------------ | ---------------------------------------- |
| ☝️ Index Finger Up      | Move Cursor  | Raise only your index finger             |
| 🤏 Thumb + Index Pinch  | Left Click   | Touch thumb tip to index tip             |
| 🤏 Thumb + Middle Pinch | Right Click  | Touch thumb tip to middle finger         |
| ✌️ Index + Middle Up    | Scroll       | Raise both fingers and move hand up/down |
| 🤏 Hold Pinch (0.6s)    | Drag & Drop  | Pinch and hold before moving             |
| 💍 Ring + Pinky Up      | Double Click | Raise only ring and pinky fingers        |
| ✊ Fist                  | Idle Mode    | Close all fingers                        |

---

# 🛠️ Tech Stack

| Technology | Purpose                          | Version  |
| ---------- | -------------------------------- | -------- |
| Python     | Core Programming Language        | 3.8+     |
| OpenCV     | Video Capture & Image Processing | 4.13.0   |
| MediaPipe  | Hand Landmark Detection          | 0.10.x   |
| pynput     | Mouse Control Automation         | Latest   |
| NumPy      | Mathematical Operations          | 1.24.4   |
| Tkinter    | GUI Framework                    | Built-in |

---

# 📁 Project Structure

```text
AirMouse/
│
├── gui.py                  # Main Application (GUI + Engine)
├── calibrate.py            # Gesture Calibration Tool
├── hand_tracking.py        # Hand Detection Module
├── airmouse_config.json    # Saved Settings (Auto-generated)
├── requirements.txt        # Project Dependencies
└── README.md               # Documentation
```

---

# ⚙️ Installation

## Prerequisites

Before installing AirMouse, ensure you have:

* Windows 10 or Windows 11
* Python 3.8 or later
* A functional webcam (built-in or external)

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/AirMouse.git
cd AirMouse
```

## Step 2 — Create a Virtual Environment

```bash
python -m venv airmouse_env
```

Activate it:

```bash
airmouse_env\Scripts\activate
```

## Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 4 — Run AirMouse

```bash
python gui.py
```

---

# 🚀 Usage

1. Launch the application:

```bash
python gui.py
```

2. The **AirMouse Control Panel** will open.
3. Click the **▶ START** button.
4. A camera window appears in the bottom-right corner.
5. Show your right hand to the webcam.
6. Keep your hand inside the yellow active-zone rectangle.
7. Use the supported gestures to control the mouse.
8. Click **⏹ STOP** or press **Q** to exit.

> 💡 For best performance, use the application in a well-lit environment.

---

# ⚙️ Configuration

All settings can be adjusted directly from the GUI.

| Setting              | Default | Description                           |
| -------------------- | ------- | ------------------------------------- |
| Smoothing            | 7       | Cursor movement smoothing             |
| Left Click Distance  | 35      | Thumb-index pinch threshold           |
| Right Click Distance | 40      | Thumb-middle pinch threshold          |
| Drag Start Distance  | 35      | Pinch threshold for drag mode         |
| Drag Hold Time       | 0.6s    | Delay before drag activates           |
| Scroll Sensitivity   | 25      | Minimum movement to trigger scrolling |
| Scroll Speed         | 4       | Scroll steps per movement             |
| Margin X             | 100     | Horizontal active-zone margin         |
| Margin Y             | 80      | Vertical active-zone margin           |
| Detection Confidence | 0.7     | MediaPipe detection threshold         |
| Tracking Confidence  | 0.6     | MediaPipe tracking threshold          |
| Camera Index         | 0       | Default webcam index                  |

All settings are automatically saved to:

```text
airmouse_config.json
```

---

# 🎯 Calibration

If gestures are not recognized accurately for your hand size, use the calibration utility.

Run:

```bash
python calibrate.py
```

## Calibration Steps

1. Launch the calibration tool.
2. Show an open hand to the camera.
3. Pinch thumb and index finger together.
4. Pinch thumb and middle finger together.
5. Press **Q** to quit.
6. The tool prints recommended threshold values.
7. Enter these values into the AirMouse settings panel.
8. Click **💾 Save Settings**.

---

# 🤝 Contributing

Contributions, issues, and feature requests are welcome.

## Steps

### 1. Fork the Repository

Create your own copy of the project.

### 2. Create a Feature Branch

```bash
git checkout -b feature/AmazingFeature
```

### 3. Commit Changes

```bash
git commit -m "Add AmazingFeature"
```

### 4. Push to GitHub

```bash
git push origin feature/AmazingFeature
```

### 5. Open a Pull Request

Submit your pull request for review.

---

# 🔮 Future Scope

Planned enhancements include:

* 🎙️ Voice + Gesture Hybrid Control
* ✋ Multi-Hand Support
* 🎛️ Custom Gesture Mapping
* 📱 Mobile Version
* 🤖 AI-Based Adaptive Gesture Learning
* 🥽 VR/AR Integration
* 🐧 Linux Support
* 🍎 macOS Support
* 🎥 Gesture Recording & Playback
* ⚡ Improved Latency & Accuracy

---

# 📄 License

This project is licensed under the MIT License.

```text
MIT License

Copyright (c) 2024 Muhammed Ajmal

Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included
in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS
BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN
AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR
IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
```

---

# 👨‍💻 Author

**Muhammed Ajmal**

* GitHub:-https://github.com/muhammed-ajmal-puthanpura
* LinkedIn:-https://www.linkedin.com/in/muhammedajmalputhanpura/

---

# 🙏 Acknowledgements

Special thanks to the open-source projects that made AirMouse possible:

* MediaPipe by Google for hand landmark detection
* OpenCV for computer vision and image processing
* pynput for mouse automation and control
* Python open-source community

---

<div align="center">

⭐ **If you found this project useful, consider giving it a star!** ⭐

Made with ❤️ by **Muhammed Ajmal**

</div>
