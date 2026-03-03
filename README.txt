╔══════════════════════════════════════════════════════════════════╗
║        AI FACE RECOGNITION ATTENDANCE SYSTEM                     ║
║        Full Setup Guide                                          ║
╚══════════════════════════════════════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  PROJECT FILES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  main.py             → Main dashboard & face recognition engine
  register_face.py    → Register new people via webcam
  view_attendance.py  → View/print attendance logs
  requirements.txt    → Python dependencies
  known_faces/        → Put face photos here (.jpg/.png)
  attendance_logs/    → Auto-generated CSV attendance records

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  STEP 1 — INSTALL DEPENDENCIES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Windows:
    pip install cmake
    pip install dlib
    pip install face_recognition opencv-python numpy

  macOS:
    brew install cmake
    pip install dlib face_recognition opencv-python numpy

  Linux (Ubuntu/Debian):
    sudo apt install cmake build-essential python3-dev
    pip install dlib face_recognition opencv-python numpy

  ⚡ Faster alternative (prebuilt dlib wheel on Windows):
    pip install https://github.com/jloh02/dlib/releases/download/v19.22/dlib-19.22.99-cp310-cp310-win_amd64.whl
    (change cp310 to your Python version, e.g. cp311 for Python 3.11)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  STEP 2 — REGISTER FACES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  Option A — Use webcam (recommended):
    python register_face.py
    → Enter name → look at camera → press SPACE

  Option B — Add photos manually:
    → Put .jpg or .png files in the known_faces/ folder
    → Name files like:  John_Smith.jpg  or  Sara_Ali.png
    → The filename (without extension) = person's display name

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  STEP 3 — RUN THE SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    python main.py

  Controls:
    Q or ESC → Quit

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  STEP 4 — VIEW ATTENDANCE LOGS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    python view_attendance.py

  Logs are also saved as CSV files in attendance_logs/
  Format: Name, Date, Time, Status

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  DASHBOARD FEATURES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✓ Live CCTV-style camera feed with scanline effect
  ✓ Green bounding boxes with corner marks on each face
  ✓ Facial landmark dots (eyes, nose, mouth)
  ✓ Name label + confidence % on each detected face
  ✓ Real-time FPS counter and graph
  ✓ Confidence history graph
  ✓ Scrolling terminal log (VS Code dark style)
  ✓ Animated radar scanner
  ✓ Particle effects
  ✓ REC indicator (blinking)
  ✓ Automatic CSV attendance logging (once per person per day)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  TROUBLESHOOTING
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Camera not found?
    → Change CAMERA_INDEX = 0 to 1 or 2 in main.py

  dlib install fails on Windows?
    → Use the prebuilt wheel link above
    → Or install Visual Studio Build Tools + CMake first

  Low FPS?
    → Lower FRAME_SCALE from 0.4 to 0.25 in main.py
    → Or change model="hog" to keep using CPU (already set)

  Face not recognized?
    → Lower CONFIDENCE_THRESH from 0.50 to 0.55 (more lenient)
    → Re-register with a clearer, well-lit photo

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  Python 3.8 – 3.11
  Webcam (USB or built-in)
  Windows / macOS / Linux




1. 📦 Installed all dependencies into the existing .venv
Your project already had a virtual environment (.venv folder) but it was empty. I installed the packages one by one using the venv's pip directly (because plain pip wasn't on your PATH):

powershell
.\.venv\Scripts\pip.exe install cmake numpy opencv-python
.\.venv\Scripts\pip.exe install dlib-bin          # prebuilt wheel, no compiling needed
.\.venv\Scripts\pip.exe install face_recognition_models click pillow --no-deps
.\.venv\Scripts\pip.exe install face_recognition --no-deps
Why dlib-bin instead of dlib? Installing dlib on Windows normally tries to compile from C++ source, which requires Visual Studio Build Tools and CMake. dlib-bin is a pre-compiled version — same library, just ready to install instantly.

2. 🐛 Fixed a bug in 

main.py
The code used cv2.FONT_HERSHEY_MONO, which doesn't exist in OpenCV 4.13. I replaced both occurrences with cv2.FONT_HERSHEY_SIMPLEX (the correct font constant):

diff
- font=cv2.FONT_HERSHEY_MONO
+ font=cv2.FONT_HERSHEY_SIMPLEX
3. 🚀 Launched the app
powershell
.\.venv\Scripts\python.exe main.py
Using 
df
..venv\Scripts\python.exe
 instead of just python because the venv's Python is what has all the installed packages.

To run it yourself anytime:
Open a PowerShell terminal in c:\Users\ACHRAF N\Downloads\files and run:

powershell
.\.venv\Scripts\python.exe main.py