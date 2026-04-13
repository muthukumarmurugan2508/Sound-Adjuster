# 🖐️ AI Hand Gesture Volume Control — v2.0

> Control your **Windows system volume** using hand gestures — no physical touch needed.  
> Works with **any audio source**: YouTube, Netflix, VLC, Spotify, games, podcasts.

---

## ✨ Features

| Feature | Details |
|---|---|
| 🤖 AI hand tracking | MediaPipe 21-point hand landmark model |
| 🔊 System volume | Controls Windows master volume via pycaw |
| 📺 Works with all media | YouTube, offline videos, Spotify, games |
| 🔒 Gesture lock | Press **L** to freeze volume at current level |
| 🔇 Mute toggle | Press **M** to instantly mute/unmute |
| 📊 Live UI | Animated volume bar, FPS counter, spectrum |
| ⚡ Smooth control | Exponential moving average removes jitter |

---

## 🖥️ System Requirements

- **OS:** Windows 10 or Windows 11 (pycaw is Windows-only)
- **Python:** 3.8 or newer
- **Webcam:** Any USB or built-in webcam
- **RAM:** 4 GB minimum

---

## 🚀 Quick Start (Recommended)

### Step 1 — Run Setup
Double-click `setup.bat`  
*(Creates a virtual environment and installs all dependencies automatically)*

### Step 2 — Launch App
Double-click `run.bat`

### Step 3 — Gesture Controls

| Gesture / Key | Action |
|---|---|
| 🤏 Pinch (thumb ↔ index finger) | Adjust volume — spread = louder, pinch = quieter |
| **M** key | Toggle mute / unmute |
| **L** key | Lock / unlock gesture control |
| **ESC** or **Q** | Quit the app |

---

## 🛠️ Manual Setup (Alternative)

Open Command Prompt in the project folder:

```cmd
:: Create virtual environment
python -m venv venv

:: Activate it
venv\Scripts\activate

:: Install dependencies
pip install -r requirements.txt

:: Run
python volume_control.py
```

---

## 📁 Project Structure

```
AI_Volume_Control/
├── volume_control.py     ← Main application script
├── requirements.txt      ← Python dependencies
├── setup.bat             ← Auto-setup script (Windows)
├── run.bat               ← One-click launcher (Windows)
└── README.md             ← This file
```

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `opencv-python` | Webcam capture & real-time frame rendering |
| `mediapipe` | AI hand landmark detection (21 keypoints) |
| `numpy` | Distance calculation & value interpolation |
| `pycaw` | Windows Core Audio API volume control |
| `comtypes` | COM interface binding for Windows Audio |

---

## ⚙️ How It Works

```
Webcam Frame
     │
     ▼
MediaPipe Hands (AI)
     │
     ▼
Thumb tip (landmark 4) + Index fingertip (landmark 8)
     │
     ▼
Euclidean distance  →  np.interp([25px, 220px] → [0%, 100%])
     │
     ▼
Exponential Moving Average (smooth = 0.82 × prev + 0.18 × new)
     │
     ▼
pycaw.SetMasterVolumeLevelScalar()  →  Windows system volume
```

---

## 🔧 Troubleshooting

| Problem | Fix |
|---|---|
| Camera not detected | Change `CAM_INDEX = 0` to `1` in `volume_control.py` |
| `ModuleNotFoundError` | Run `setup.bat` or `pip install -r requirements.txt` |
| `pycaw` ImportError | Ensure you are on Windows; reinstall with `pip install pycaw comtypes` |
| Hand not detected | Improve lighting; keep hand fully visible; avoid busy backgrounds |
| Volume not changing | Run Command Prompt as Administrator |
| App is slow / laggy | Lower `CAM_WIDTH`/`CAM_HEIGHT` in the script (e.g. 640×480) |

---

## 💡 Tips for Best Results

- **Lighting:** Ensure your hand is well-lit — avoid backlighting
- **Distance:** Keep your hand 30–60 cm from the webcam
- **Background:** Plain backgrounds improve hand detection accuracy
- **Speed:** Move your fingers slowly for precise volume control
- **Lock:** Press **L** to lock volume when you don't want accidental changes

---

## 🧑‍💻 Resume Highlights

This project demonstrates:
- **Computer Vision** — Real-time video processing with OpenCV
- **AI/ML** — MediaPipe Hands neural network pipeline
- **Signal Processing** — Exponential Moving Average smoothing
- **Windows API Integration** — pycaw + COM interface via ctypes
- **Clean Architecture** — Modular design with separate classes for Audio, Detection, and UI
- **UX Design** — Animated spectrum, volume bar, gesture lock, mute feature

---

## 📄 License

MIT — Free to use, modify, and share.
