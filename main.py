"""
╔══════════════════════════════════════════════════════════════╗
║        AI FACE RECOGNITION ATTENDANCE SYSTEM                 ║
║        Split-Screen Dashboard | Real-Time Detection          ║
╚══════════════════════════════════════════════════════════════╝
"""

import cv2
import numpy as np
import face_recognition
import os
import csv
import time
import datetime
import threading
import random
import math
from collections import deque

# ──────────────────────────────────────────────
#  CONFIGURATION
# ──────────────────────────────────────────────
KNOWN_FACES_DIR  = "known_faces"
ATTENDANCE_LOG   = "attendance_logs/attendance.csv"
CONFIDENCE_THRESH = 0.50        # lower = stricter
FRAME_SCALE       = 0.4         # shrink for speed
CAMERA_INDEX      = 0

# Colors  (BGR)
NEON_GREEN  = (0,   255, 128)
NEON_CYAN   = (0,   255, 255)
NEON_YELLOW = (0,   220, 255)
DARK_BG     = (10,  15,  10 )
PANEL_BG    = (15,  22,  15 )
RED         = (0,   80,  255)
WHITE       = (220, 230, 220)
DIM_GREEN   = (0,   120, 60 )

# ──────────────────────────────────────────────
#  ATTENDANCE LOGGER
# ──────────────────────────────────────────────
class AttendanceLogger:
    def __init__(self):
        os.makedirs("attendance_logs", exist_ok=True)
        self.today      = datetime.date.today().strftime("%Y-%m-%d")
        self.log_file   = f"attendance_logs/attendance_{self.today}.csv"
        self.marked     = set()
        self._init_file()

    def _init_file(self):
        if not os.path.exists(self.log_file):
            with open(self.log_file, "w", newline="") as f:
                csv.writer(f).writerow(["Name", "Date", "Time", "Status"])

    def mark(self, name):
        if name not in self.marked:
            self.marked.add(name)
            ts = datetime.datetime.now()
            with open(self.log_file, "a", newline="") as f:
                csv.writer(f).writerow(
                    [name, ts.strftime("%Y-%m-%d"),
                     ts.strftime("%H:%M:%S"), "PRESENT"])
            return True
        return False

# ──────────────────────────────────────────────
#  KNOWN FACES LOADER
# ──────────────────────────────────────────────
def load_known_faces():
    encodings, names = [], []
    if not os.path.exists(KNOWN_FACES_DIR):
        os.makedirs(KNOWN_FACES_DIR)
        return encodings, names
    for fname in os.listdir(KNOWN_FACES_DIR):
        if fname.lower().endswith((".jpg", ".jpeg", ".png")):
            path = os.path.join(KNOWN_FACES_DIR, fname)
            img  = face_recognition.load_image_file(path)
            encs = face_recognition.face_encodings(img)
            if encs:
                encodings.append(encs[0])
                names.append(os.path.splitext(fname)[0].replace("_", " ").title())
    return encodings, names

# ──────────────────────────────────────────────
#  DASHBOARD RENDERER
# ──────────────────────────────────────────────
class Dashboard:
    def __init__(self, width=1400, height=800):
        self.W, self.H = width, height
        # Terminal log buffer
        self.log_lines  = deque(maxlen=18)
        self.fps_hist   = deque([0]*60, maxlen=60)
        self.conf_hist  = deque([0]*60, maxlen=60)
        self.frame_count = 0
        self.start_time  = time.time()
        self.fps         = 0
        self.detected    = []
        self.scan_angle  = 0
        self.pulse       = 0
        self.particles   = [self._new_particle() for _ in range(40)]
        self._add_log("SYSTEM", "AI Attendance System v2.0 ONLINE")
        self._add_log("SYSTEM", "Loading face recognition engine...")
        self._add_log("SYSTEM", "Camera feed initialized")
        self._add_log("NET",    "Neural network weights loaded")
        self._add_log("SYSTEM", "Ready — awaiting face detection")

    def _new_particle(self):
        return {
            "x": random.randint(0, 680),
            "y": random.randint(0, self.H),
            "vy": random.uniform(0.3, 1.2),
            "alpha": random.uniform(0.3, 1.0),
            "size": random.randint(1, 3)
        }

    def _add_log(self, tag, msg):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_lines.append((ts, tag, msg))

    def notify(self, name, conf, new_mark):
        conf_pct = int((1 - conf) * 100)
        if new_mark:
            self._add_log("✓ MATCH", f"Identity Verified: {name} [{conf_pct}%]")
            self._add_log("ATTEND", f"Attendance marked → {name}")
        else:
            self._add_log("INFO",  f"Already marked: {name}")
        self.conf_hist.append(conf_pct)

    def notify_unknown(self):
        self._add_log("WARN", "Unknown face detected — no match found")
        self.conf_hist.append(20)

    # ── Drawing helpers ──────────────────────────
    def _draw_grid(self, canvas, x0, y0, x1, y1, cols=20, rows=12, alpha=0.15):
        overlay = canvas.copy()
        step_x  = (x1 - x0) // cols
        step_y  = (y1 - y0) // rows
        for i in range(cols + 1):
            xp = x0 + i * step_x
            cv2.line(overlay, (xp, y0), (xp, y1), DIM_GREEN, 1)
        for j in range(rows + 1):
            yp = y0 + j * step_y
            cv2.line(overlay, (x0, yp), (x1, yp), DIM_GREEN, 1)
        cv2.addWeighted(overlay, alpha, canvas, 1 - alpha, 0, canvas)

    def _draw_text(self, canvas, text, x, y, color=NEON_GREEN,
                   scale=0.45, thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
        cv2.putText(canvas, text, (x, y), font, scale, color, thickness, cv2.LINE_AA)

    def _draw_graph(self, canvas, data, x0, y0, w, h, color=NEON_GREEN, label=""):
        pts  = list(data)[-w:]
        maxv = max(max(pts) if pts else 1, 1)
        # background
        cv2.rectangle(canvas, (x0, y0), (x0+w, y0+h), (20, 30, 20), -1)
        cv2.rectangle(canvas, (x0, y0), (x0+w, y0+h), DIM_GREEN, 1)
        # bars / line
        bar_w = max(w // len(pts), 1) if pts else 1
        for i, v in enumerate(pts):
            bh = int(v / maxv * (h - 4))
            bx = x0 + i * (w // len(pts))
            cv2.rectangle(canvas, (bx, y0+h-bh), (bx+bar_w-1, y0+h), color, -1)
        if label:
            self._draw_text(canvas, label, x0+4, y0+12, DIM_GREEN, 0.35)

    def _draw_radar(self, canvas, cx, cy, r):
        self.scan_angle = (self.scan_angle + 2) % 360
        for ring in [r//3, 2*r//3, r]:
            cv2.circle(canvas, (cx, cy), ring, DIM_GREEN, 1)
        cv2.line(canvas, (cx-r, cy), (cx+r, cy), DIM_GREEN, 1)
        cv2.line(canvas, (cx, cy-r), (cx, cy+r), DIM_GREEN, 1)
        # sweep
        rad  = math.radians(self.scan_angle)
        ex   = int(cx + r * math.cos(rad))
        ey   = int(cy + r * math.sin(rad))
        sweep = canvas.copy()
        for i in range(60):
            a   = math.radians(self.scan_angle - i)
            ex2 = int(cx + r * math.cos(a))
            ey2 = int(cy + r * math.sin(a))
            al  = max(0, 1 - i/60)
            col = tuple(int(c * al) for c in NEON_GREEN)
            cv2.line(sweep, (cx, cy), (ex2, ey2), col, 1)
        cv2.addWeighted(sweep, 0.6, canvas, 0.4, 0, canvas)
        cv2.line(canvas, (cx, cy), (ex, ey), NEON_GREEN, 2)
        # blips (random dots)
        random.seed(42)
        for _ in range(5):
            angle = random.uniform(0, 360)
            dist  = random.uniform(0, r)
            bx = int(cx + dist * math.cos(math.radians(angle)))
            by = int(cy + dist * math.sin(math.radians(angle)))
            cv2.circle(canvas, (bx, by), 3, NEON_GREEN, -1)

    def _update_particles(self, canvas):
        for p in self.particles:
            p["y"] += p["vy"]
            if p["y"] > self.H:
                p.update(self._new_particle())
                p["y"] = 0
            col = tuple(int(c * p["alpha"]) for c in DIM_GREEN)
            cv2.circle(canvas, (int(p["x"]), int(p["y"])), p["size"], col, -1)

    # ── Main render ─────────────────────────────
    def render(self, frame, faces):
        self.frame_count += 1
        self.pulse = (self.pulse + 3) % 360
        elapsed    = time.time() - self.start_time
        self.fps   = self.frame_count / max(elapsed, 0.001)
        self.fps_hist.append(self.fps)

        canvas = np.full((self.H, self.W, 3), DARK_BG, dtype=np.uint8)

        # Particles
        self._update_particles(canvas)

        # ── Left panel: camera feed (W=700) ─────
        cam_w, cam_h = 700, 560
        cam_x0, cam_y0 = 10, 50

        if frame is not None:
            cam_frame = cv2.resize(frame, (cam_w, cam_h))
            # scanline effect
            for row in range(0, cam_h, 4):
                cam_frame[row, :] = (cam_frame[row, :] * 0.6).astype(np.uint8)
            canvas[cam_y0:cam_y0+cam_h, cam_x0:cam_x0+cam_w] = cam_frame
        else:
            # no camera
            cv2.rectangle(canvas, (cam_x0, cam_y0),
                          (cam_x0+cam_w, cam_y0+cam_h), (20, 30, 20), -1)
            self._draw_text(canvas, "NO CAMERA SIGNAL",
                            cam_x0+220, cam_y0+cam_h//2, RED, 0.8, 2)

        # Camera border + corner marks
        cv2.rectangle(canvas, (cam_x0, cam_y0),
                      (cam_x0+cam_w, cam_y0+cam_h), NEON_GREEN, 2)
        for cx2, cy2, dx, dy in [
            (cam_x0, cam_y0, 1, 1), (cam_x0+cam_w, cam_y0, -1, 1),
            (cam_x0, cam_y0+cam_h, 1, -1), (cam_x0+cam_w, cam_y0+cam_h, -1, -1)
        ]:
            cv2.line(canvas, (cx2, cy2), (cx2+dx*20, cy2), NEON_CYAN, 3)
            cv2.line(canvas, (cx2, cy2), (cx2, cy2+dy*20), NEON_CYAN, 3)

        # Draw face boxes on camera area
        if frame is not None:
            fh, fw = frame.shape[:2]
            sx = cam_w / fw
            sy = cam_h / fh
            for (top, right, bottom, left, name, dist) in faces:
                tx = int(left * sx) + cam_x0
                ty = int(top  * sy) + cam_y0
                bx = int(right  * sx) + cam_x0
                by = int(bottom * sy) + cam_y0
                conf_pct = int((1 - dist) * 100) if dist <= 1 else 0
                color    = NEON_GREEN if name != "Unknown" else RED

                # Animated corners only
                corner = 18
                for ax, ay, dx, dy in [
                    (tx, ty, 1, 1), (bx, ty, -1, 1),
                    (tx, by, 1, -1), (bx, by, -1, -1)
                ]:
                    cv2.line(canvas, (ax, ay), (ax+dx*corner, ay), color, 2)
                    cv2.line(canvas, (ax, ay), (ax, ay+dy*corner), color, 2)

                # Landmarks dots
                lm_color = NEON_CYAN
                face_h   = by - ty
                face_w   = bx - tx
                cx_face  = (tx + bx) // 2
                cy_face  = (ty + by) // 2
                # eyes, nose, mouth approximate
                for lx, ly in [
                    (cx_face - face_w//5, cy_face - face_h//8),
                    (cx_face + face_w//5, cy_face - face_h//8),
                    (cx_face, cy_face + face_h//16),
                    (cx_face - face_w//7, cy_face + face_h//5),
                    (cx_face + face_w//7, cy_face + face_h//5),
                ]:
                    cv2.circle(canvas, (lx, ly), 3, lm_color, -1)

                # Label
                label = f"{name}  {conf_pct}%"
                (tw2, th2), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                cv2.rectangle(canvas, (tx, ty-22), (tx+tw2+8, ty), (0,0,0), -1)
                self._draw_text(canvas, label, tx+4, ty-6, color, 0.5, 1)

        # ── Header bar ─────────────────────────
        cv2.rectangle(canvas, (0, 0), (self.W, 42), PANEL_BG, -1)
        cv2.line(canvas, (0, 42), (self.W, 42), NEON_GREEN, 1)
        title = "[ AI FACE RECOGNITION  ·  ATTENDANCE SYSTEM  ·  LIVE ]"
        self._draw_text(canvas, title, 10, 28, NEON_GREEN, 0.65, 1)
        ts_now = datetime.datetime.now().strftime("%Y-%m-%d   %H:%M:%S")
        self._draw_text(canvas, ts_now, self.W-240, 28, NEON_CYAN, 0.5)

        # ── Camera label ───────────────────────
        self._draw_text(canvas, "[ LIVE CCTV FEED — CAM_01 ]",
                        cam_x0+4, cam_y0-8, NEON_GREEN, 0.42)
        rec_col = NEON_GREEN if int(time.time()*2) % 2 == 0 else RED
        cv2.circle(canvas, (cam_x0+cam_w-18, cam_y0+14), 7, rec_col, -1)
        self._draw_text(canvas, "REC", cam_x0+cam_w-55, cam_y0+19,
                        NEON_GREEN, 0.38)

        # ── Bottom-left metrics bar ─────────────
        mx0, my0 = cam_x0, cam_y0+cam_h+10
        self._draw_grid(canvas, mx0, my0, mx0+cam_w, my0+175)
        cv2.rectangle(canvas, (mx0, my0), (mx0+cam_w, my0+175), PANEL_BG, -1)
        cv2.rectangle(canvas, (mx0, my0), (mx0+cam_w, my0+175), DIM_GREEN, 1)

        self._draw_text(canvas, "[ SYSTEM METRICS ]", mx0+8, my0+18,
                        NEON_GREEN, 0.45)
        # FPS
        fps_color = NEON_GREEN if self.fps > 20 else NEON_YELLOW
        self._draw_text(canvas, f"FPS  :  {self.fps:5.1f}", mx0+8, my0+42,
                        fps_color, 0.5)
        # Faces
        self._draw_text(canvas, f"FACES:  {len(faces)}", mx0+8, my0+62,
                        NEON_CYAN, 0.5)
        # Frame
        self._draw_text(canvas, f"FRAME:  {self.frame_count}", mx0+8, my0+82,
                        WHITE, 0.5)
        # Confidence latest
        last_conf = list(self.conf_hist)[-1] if self.conf_hist else 0
        conf_col  = NEON_GREEN if last_conf > 80 else NEON_YELLOW
        self._draw_text(canvas, f"CONF :  {last_conf}%", mx0+8, my0+102,
                        conf_col, 0.5)
        # Status
        status = "Identity Verified" if faces and faces[0][4] != "Unknown" \
                 else ("Face Detected" if faces else "Scanning...")
        self._draw_text(canvas, f"STATUS: {status}", mx0+8, my0+122,
                        NEON_GREEN, 0.45)

        # Mini graphs
        self._draw_graph(canvas, self.fps_hist,  mx0+250, my0+30,
                         200, 80, NEON_GREEN,  "FPS HISTORY")
        self._draw_graph(canvas, self.conf_hist, mx0+460, my0+30,
                         220, 80, NEON_CYAN, "CONFIDENCE %")

        # Progress bar
        bar_val = min(self.fps / 60, 1.0)
        bw = cam_w - 20
        cv2.rectangle(canvas, (mx0+10, my0+148), (mx0+10+bw, my0+162),
                      (30, 40, 30), -1)
        cv2.rectangle(canvas, (mx0+10, my0+148),
                      (mx0+10+int(bw*bar_val), my0+162), NEON_GREEN, -1)
        self._draw_text(canvas, "PROCESSING LOAD", mx0+12, my0+160,
                        DARK_BG, 0.38, 1)

        # ── Right panel: terminal + radar ──────
        rp_x = 720
        rp_w = self.W - rp_x - 10

        # Terminal
        term_h = 420
        cv2.rectangle(canvas, (rp_x, 50), (rp_x+rp_w, 50+term_h), PANEL_BG, -1)
        self._draw_grid(canvas, rp_x, 50, rp_x+rp_w, 50+term_h, 30, 20, 0.08)
        cv2.rectangle(canvas, (rp_x, 50), (rp_x+rp_w, 50+term_h), NEON_GREEN, 1)
        # Corner marks
        for cx3, cy3, dx3, dy3 in [
            (rp_x, 50, 1, 1), (rp_x+rp_w, 50, -1, 1),
            (rp_x, 50+term_h, 1, -1), (rp_x+rp_w, 50+term_h, -1, -1)
        ]:
            cv2.line(canvas, (cx3, cy3), (cx3+dx3*15, cy3), NEON_CYAN, 2)
            cv2.line(canvas, (cx3, cy3), (cx3, cy3+dy3*15), NEON_CYAN, 2)

        self._draw_text(canvas, "[ TERMINAL — SYSTEM LOG ]",
                        rp_x+8, 68, NEON_GREEN, 0.42)
        # Blink cursor
        blink = "█" if int(time.time()*2) % 2 == 0 else " "
        for i, (ts, tag, msg) in enumerate(self.log_lines):
            y_pos = 90 + i * 20
            tag_col = {
                "SYSTEM": NEON_GREEN, "NET": NEON_CYAN,
                "✓ MATCH": NEON_GREEN, "ATTEND": NEON_YELLOW,
                "WARN": RED, "INFO": WHITE
            }.get(tag, NEON_GREEN)
            line = f"{ts}  [{tag:8s}]  {msg}"
            self._draw_text(canvas, line[:72], rp_x+8, y_pos, tag_col, 0.38)
        # Cursor on last line
        last_y = 90 + len(self.log_lines) * 20
        self._draw_text(canvas, f"> {blink}", rp_x+8, last_y, NEON_GREEN, 0.38)

        # ── Radar panel ─────────────────────────
        rad_y0 = 50 + term_h + 10
        rad_h  = self.H - rad_y0 - 10
        cv2.rectangle(canvas, (rp_x, rad_y0), (rp_x+rp_w, rad_y0+rad_h),
                      PANEL_BG, -1)
        self._draw_grid(canvas, rp_x, rad_y0, rp_x+rp_w, rad_y0+rad_h,
                        20, 12, 0.08)
        cv2.rectangle(canvas, (rp_x, rad_y0), (rp_x+rp_w, rad_y0+rad_h),
                      NEON_GREEN, 1)
        self._draw_text(canvas, "[ DETECTION RADAR ]",
                        rp_x+8, rad_y0+18, NEON_GREEN, 0.42)

        radar_cx = rp_x + rp_w // 2
        radar_cy = rad_y0 + rad_h // 2 + 10
        radar_r  = min(rp_w, rad_h) // 2 - 20
        self._draw_radar(canvas, radar_cx, radar_cy, radar_r)

        # Right-side stats panel (vertical)
        stats_x = rp_x + rp_w + 5
        # Already at canvas edge, skip

        # ── Vertical separator ─────────────────
        cv2.line(canvas, (rp_x-5, 0), (rp_x-5, self.H), DIM_GREEN, 1)

        # ── Bottom status bar ──────────────────
        cv2.rectangle(canvas, (720, rad_y0), (1380, self.H-10), PANEL_BG, -1)

        return canvas


# ──────────────────────────────────────────────
#  MAIN APPLICATION
# ──────────────────────────────────────────────
def main():
    print("\n╔══════════════════════════════════════════════╗")
    print("║   AI FACE RECOGNITION ATTENDANCE SYSTEM      ║")
    print("╚══════════════════════════════════════════════╝\n")

    print("[*] Loading known faces...")
    known_encs, known_names = load_known_faces()
    print(f"[✓] Loaded {len(known_names)} known face(s): {known_names}")

    logger    = AttendanceLogger()
    dashboard = Dashboard(width=1400, height=800)

    print("[*] Opening camera...")
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    if not cap.isOpened():
        print("[!] Camera not found — running in demo mode (press Q to quit)")

    face_locations  = []
    face_names      = []
    face_distances  = []
    process_this    = True
    last_detect_t   = 0

    print("\n[✓] Dashboard running  |  Press Q to quit\n")

    while True:
        ret, frame = cap.read()
        raw_frame  = frame.copy() if ret else None

        if ret and process_this:
            small = cv2.resize(frame, (0, 0), fx=FRAME_SCALE, fy=FRAME_SCALE)
            rgb   = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

            locs   = face_recognition.face_locations(rgb, model="hog")
            encs   = face_recognition.face_encodings(rgb, locs)

            face_locations = []
            face_names     = []
            face_distances = []

            for enc, loc in zip(encs, locs):
                name = "Unknown"
                dist = 1.0

                if known_encs:
                    dists = face_recognition.face_distance(known_encs, enc)
                    best  = np.argmin(dists)
                    dist  = dists[best]
                    if dist < CONFIDENCE_THRESH:
                        name = known_names[best]

                # Scale back
                t, r, b, l = loc
                scale_inv = int(1 / FRAME_SCALE)
                top, right, bottom, left = (t*scale_inv, r*scale_inv,
                                            b*scale_inv, l*scale_inv)
                face_locations.append((top, right, bottom, left, name, dist))

                if name != "Unknown":
                    new = logger.mark(name)
                    dashboard.notify(name, dist, new)
                else:
                    dashboard.notify_unknown()

            dashboard.detected = face_locations
            last_detect_t = time.time()

        process_this = not process_this

        # Build display list
        display_faces = face_locations if (time.time()-last_detect_t) < 1.5 else []

        canvas = dashboard.render(raw_frame, display_faces)
        cv2.imshow("AI Face Recognition Attendance System", canvas)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"\n[✓] Session ended. Attendance saved to: attendance_logs/")

if __name__ == "__main__":
    main()
