"""
╔══════════════════════════════════════════════════════╗
║        FACE REGISTRATION TOOL                        ║
║  Captures your face from webcam & saves to known_faces/
╚══════════════════════════════════════════════════════╝

Run:  python register_face.py
"""

import cv2
import os
import time

KNOWN_FACES_DIR = "known_faces"
NEON_GREEN = (0, 255, 128)
RED        = (0, 80, 255)
WHITE      = (220, 230, 220)

def register():
    os.makedirs(KNOWN_FACES_DIR, exist_ok=True)

    name = input("\nEnter person's name (e.g. John_Smith): ").strip()
    if not name:
        print("Name cannot be empty.")
        return

    save_path = os.path.join(KNOWN_FACES_DIR, f"{name}.jpg")
    if os.path.exists(save_path):
        over = input(f"[!] {name}.jpg already exists. Overwrite? (y/n): ")
        if over.lower() != 'y':
            return

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[!] Cannot open camera.")
        return

    print(f"\n[*] Camera open. Look at the camera.")
    print("    Press SPACE to capture | Q to cancel\n")

    countdown = None
    saved     = False

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()
        h, w    = frame.shape[:2]

        # Guide box
        cx, cy = w // 2, h // 2
        bw, bh = 220, 280
        cv2.rectangle(display, (cx-bw//2, cy-bh//2),
                      (cx+bw//2, cy+bh//2), NEON_GREEN, 2)

        cv2.putText(display,
            f"Registering: {name}",
            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, NEON_GREEN, 1)
        cv2.putText(display,
            "SPACE = Capture  |  Q = Cancel",
            (10, h-15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1)
        cv2.putText(display,
            "Align face in the box",
            (cx-bw//2, cy-bh//2-8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, NEON_GREEN, 1)

        if countdown is not None:
            elapsed = time.time() - countdown
            remaining = 3 - int(elapsed)
            if remaining > 0:
                cv2.putText(display, str(remaining),
                    (cx-20, cy+20), cv2.FONT_HERSHEY_SIMPLEX,
                    3.0, NEON_GREEN, 4, cv2.LINE_AA)
            else:
                cv2.imwrite(save_path, frame)
                saved = True
                print(f"\n[✓] Face saved → {save_path}")
                break

        cv2.imshow("Face Registration", display)
        key = cv2.waitKey(1) & 0xFF
        if key == ord(' ') and countdown is None:
            countdown = time.time()
            print("[*] Capturing in 3 seconds...")
        elif key in (ord('q'), 27):
            print("[!] Registration cancelled.")
            break

    cap.release()
    cv2.destroyAllWindows()

    if saved:
        print(f"\n[✓] '{name}' registered successfully!")
        print("    Now run:  python main.py\n")
    else:
        print("\n[!] No face was saved.")

if __name__ == "__main__":
    register()
