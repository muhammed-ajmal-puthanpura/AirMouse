print("Hello! Python is working!")
print("Starting library checks...")

# Test 1
try:
    import cv2
    print(f"✅ OpenCV works: {cv2.__version__}")
except Exception as e:
    print(f"❌ OpenCV error: {e}")

# Test 2
try:
    import mediapipe as mp
    print(f"✅ MediaPipe works: {mp.__version__}")
except Exception as e:
    print(f"❌ MediaPipe error: {e}")

# Test 3
try:
    import numpy as np
    print(f"✅ NumPy works: {np.__version__}")
except Exception as e:
    print(f"❌ NumPy error: {e}")

# Test 4
try:
    from pynput.mouse import Controller
    mouse = Controller()
    print(f"✅ Pynput works: cursor at {mouse.position}")
except Exception as e:
    print(f"❌ Pynput error: {e}")

# Test 5
try:
    import cv2
    cap = cv2.VideoCapture(0)
    if cap.isOpened():
        print("✅ Webcam works!")
        cap.release()
    else:
        print("❌ Webcam not found!")
except Exception as e:
    print(f"❌ Webcam error: {e}")

print("\nDone!")
input("Press Enter to close...")