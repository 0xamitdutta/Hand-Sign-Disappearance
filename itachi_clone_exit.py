import math
import os
import time
import cv2
import mediapipe as mp
import numpy as np
import pygame
import pyvirtualcam

# --- Configuration ---
CAMERA_INDEX = 2  # FaceTime HD Camera (confirmed working at Index 2)
SOUND_FILE = "itachi_exit.mp3"
CROW_VIDEO_FILE = "crows_green.mp4"
BG_IMAGE_FILE = "empty_room.jpg"
HOLD_DURATION = 0.5  # Seconds to hold the clone seal
CROSS_THRESHOLD = 0.22  # Sensitivity for crossed hands
# ---------------------

# Initialize audio
pygame.mixer.init()
exit_sound = pygame.mixer.Sound(SOUND_FILE) if os.path.exists(SOUND_FILE) else None

# Initialize MediaPipe Hands (lighter model for smoother FPS)
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=0,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
)
mp_draw = mp.solutions.drawing_utils


def dist(p1, p2):
    return math.hypot(p1.x - p2.x, p1.y - p2.y)


def is_two_fingers_extended(hand_lms):
    lm = hand_lms.landmark
    wrist = lm[0]

    def is_extended(tip_idx, pip_idx):
        return dist(lm[tip_idx], wrist) > dist(lm[pip_idx], wrist) * 1.15

    def is_curled(tip_idx, pip_idx):
        return dist(lm[tip_idx], wrist) < dist(lm[pip_idx], wrist) * 1.1

    return (
        is_extended(8, 6)
        and is_extended(12, 10)
        and is_curled(16, 14)
        and is_curled(20, 18)
    )


def is_clone_seal(multi_hand_landmarks):
    if not multi_hand_landmarks or len(multi_hand_landmarks) < 2:
        return False

    h1, h2 = multi_hand_landmarks[0], multi_hand_landmarks[1]
    if not (is_two_fingers_extended(h1) and is_two_fingers_extended(h2)):
        return False

    lm1, lm2 = h1.landmark, h2.landmark
    h1_x = (lm1[6].x + lm1[10].x + lm1[8].x + lm1[12].x) / 4
    h1_y = (lm1[6].y + lm1[10].y + lm1[8].y + lm1[12].y) / 4
    h2_x = (lm2[6].x + lm2[10].x + lm2[8].x + lm2[12].x) / 4
    h2_y = (lm2[6].y + lm2[10].y + lm2[8].y + lm2[12].y) / 4

    return math.hypot(h1_x - h2_x, h1_y - h2_y) < CROSS_THRESHOLD


def overlay_green_screen(bg_frame, fg_frame):
    """Replaces green pixels in fg_frame with bg_frame."""
    hsv = cv2.cvtColor(fg_frame, cv2.COLOR_BGR2HSV)
    lower_green = np.array([35, 60, 40])
    upper_green = np.array([85, 255, 255])
    mask = cv2.inRange(hsv, lower_green, upper_green)
    mask_inv = cv2.bitwise_not(mask)

    bg_part = cv2.bitwise_and(bg_frame, bg_frame, mask=mask)
    fg_part = cv2.bitwise_and(fg_frame, fg_frame, mask=mask_inv)
    return cv2.add(bg_part, fg_part)


def play_genjutsu_exit(cam, last_frame, width, height):
    if exit_sound:
        exit_sound.play()

    # Load empty room snapshot (falls back to black if not saved yet)
    if os.path.exists(BG_IMAGE_FILE):
        empty_room = cv2.imread(BG_IMAGE_FILE)
        empty_room = cv2.resize(empty_room, (width, height))
    else:
        empty_room = np.zeros((height, width, 3), dtype=np.uint8)

    if os.path.exists(CROW_VIDEO_FILE):
        crow_cap = cv2.VideoCapture(CROW_VIDEO_FILE)
        if not crow_cap.isOpened():
            print(f"Error: Could not open {CROW_VIDEO_FILE}")

        total_frames = max(int(crow_cap.get(cv2.CAP_PROP_FRAME_COUNT)), 1)
        idx = 0

        while crow_cap.isOpened():
            ret, crow_frame = crow_cap.read()
            if not ret:
                if idx == 0:
                    print(
                        f"Error: Could not decode frames from {CROW_VIDEO_FILE}. Re-encode to H.264."
                    )
                break

            crow_frame = cv2.resize(crow_frame, (width, height))
            alpha = max(0.0, 1.0 - (idx / total_frames))

            # Crossfade from you -> your empty room while crows fly across
            transition_bg = cv2.addWeighted(last_frame, alpha, empty_room, 1.0 - alpha, 0)
            blended = overlay_green_screen(transition_bg, crow_frame)

            cam.send(cv2.cvtColor(blended, cv2.COLOR_BGR2RGB))
            cam.sleep_until_next_frame()
            cv2.imshow("Itachi Exit Preview (Press q to quit)", blended)
            cv2.waitKey(1)
            idx += 1

        crow_cap.release()
    else:
        for step in range(30):
            alpha = max(0.0, 1.0 - (step / 30.0))
            transition_bg = cv2.addWeighted(last_frame, alpha, empty_room, 1.0 - alpha, 0)
            cam.send(cv2.cvtColor(transition_bg, cv2.COLOR_BGR2RGB))
            cam.sleep_until_next_frame()
            cv2.imshow("Itachi Exit Preview (Press q to quit)", transition_bg)
            cv2.waitKey(1)

    # Stay on your empty room until you press 'q'
    print("Disappeared! Press 'q' in the preview window to quit.")
    while True:
        cam.send(cv2.cvtColor(empty_room, cv2.COLOR_BGR2RGB))
        cam.sleep_until_next_frame()
        cv2.imshow("Itachi Exit Preview (Press q to quit)", empty_room)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break


cap = cv2.VideoCapture(CAMERA_INDEX)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

ret, test_frame = cap.read()
if not ret:
    raise RuntimeError(f"Could not access webcam at index {CAMERA_INDEX}.")

height, width = test_frame.shape[:2]
fps = int(cap.get(cv2.CAP_PROP_FPS)) or 30
hold_start = None

print(f"Camera OK: {width}x{height} @ {fps}fps")
print("Controls: Click the preview window, press 'b' to save empty room, 'q' to quit.")

cv2.namedWindow("Itachi Exit Preview (Press q to quit)", cv2.WINDOW_NORMAL)

with pyvirtualcam.Camera(width=width, height=height, fps=fps) as cam:
    print(f"Virtual camera started: {cam.device}")
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            print("Failed to grab frame")
            time.sleep(0.1)
            continue

        frame = cv2.flip(frame, 1)
        clean_frame = frame.copy()

        # Run hand detection on a small copy for speed
        small_frame = cv2.resize(frame, (320, 180))
        rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_small)

        num_hands = len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0
        detected = is_clone_seal(results.multi_hand_landmarks)

        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

        cv2.putText(
            frame,
            f"Hands: {num_hands}/2  |  'b': Save room  'q': Quit",
            (20, 90),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0) if num_hands == 2 else (0, 165, 255),
            2,
        )

        if detected:
            if hold_start is None:
                hold_start = time.time()
            elapsed = time.time() - hold_start
            progress = min(elapsed / HOLD_DURATION, 1.0)

            cv2.putText(
                frame,
                f"CLONE SEAL: {int(progress * 100)}%",
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.1,
                (0, 0, 255),
                3,
            )

            if elapsed >= HOLD_DURATION:
                print("Kage Bunshin no Jutsu! Vanishing into empty room...")
                play_genjutsu_exit(cam, clean_frame, width, height)
                break
        else:
            hold_start = None

        cam.send(cv2.cvtColor(clean_frame, cv2.COLOR_BGR2RGB))
        cam.sleep_until_next_frame()

        cv2.imshow("Itachi Exit Preview (Press q to quit)", frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("b"):
            cv2.imwrite(BG_IMAGE_FILE, clean_frame)
            print("Saved empty room background!")
        elif key == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
pygame.mixer.quit()