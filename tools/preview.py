import time

import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision

options = vision.HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="hand_landmarker.task"),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
)
cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
start = time.monotonic()

with vision.HandLandmarker.create_from_options(options) as tracker:
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)  # mirror view
        image = mp.Image(image_format=mp.ImageFormat.SRGB,
                         data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        result = tracker.detect_for_video(image, int((time.monotonic() - start) * 1000))
        for hand in result.hand_landmarks:
            for p in hand:
                cv2.circle(frame, (int(p.x * 640), int(p.y * 480)), 4, (0, 255, 0), -1)
        text = "HAND FOUND" if result.hand_landmarks else "NO HAND"
        color = (0, 255, 0) if result.hand_landmarks else (0, 0, 255)
        cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        cv2.imshow("Preview - press q to quit", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
cap.release()
cv2.destroyAllWindows()
