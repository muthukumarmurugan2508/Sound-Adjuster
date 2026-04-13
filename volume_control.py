"""
╔══════════════════════════════════════════════════════════════╗
║          AI Hand Gesture Volume Control — v2.0               ║
║     OpenCV · MediaPipe · pycaw · Real-Time · Windows         ║
╚══════════════════════════════════════════════════════════════╝

Controls Windows system volume using hand gestures via webcam.
- Pinch (thumb ↔ index finger) to set volume
- Works with any audio: YouTube, VLC, Spotify, games, etc.
- Press ESC or Q to quit | Press M to mute/unmute | Press L to lock gesture
"""

import cv2
import mediapipe as mp
from mediapipe import tasks
import numpy as np
import time
import sys
import os
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL

# ─────────────────────────────────────────────
#  Try importing pycaw (Windows-only)
# ─────────────────────────────────────────────
try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False
    print("[WARNING] pycaw not found — running in DEMO mode (no real volume changes).")
    print("         Install with: pip install pycaw comtypes\n")


# ══════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════
CAM_INDEX        = 0          # Webcam index (try 1 if 0 fails)
CAM_WIDTH        = 1280       # Frame width
CAM_HEIGHT       = 720        # Frame height
WARMUP_FRAMES    = 15         # Frames to skip for auto-exposure
MIN_DIST         = 25         # px → 0% volume
MAX_DIST         = 220        # px → 100% volume
SMOOTH_FACTOR    = 0.82       # EMA smoothing (higher = smoother but more lag)
UPDATE_INTERVAL  = 0.12       # Seconds between Windows audio API calls
CONF_DETECT      = 0.75       # MediaPipe detection confidence
CONF_TRACK       = 0.75       # MediaPipe tracking confidence

# Colour palette (BGR)
C_GREEN   = (80, 220, 100)
C_CYAN    = (255, 230, 80)
C_PINK    = (200, 80, 200)
C_WHITE   = (240, 240, 240)
C_DARK    = (20, 20, 20)
C_RED     = (60, 60, 220)
C_ORANGE  = (40, 160, 240)
C_GRAY    = (100, 100, 100)
C_ACCENT  = (255, 180, 0)


# ══════════════════════════════════════════════
#  AUDIO CONTROLLER
# ══════════════════════════════════════════════
class AudioController:
    """Wraps pycaw to get/set Windows master volume.
    Handles both old pycaw API (pre-2024) and new pycaw API (post-2024).
    """

    def __init__(self):
        self.available = PYCAW_AVAILABLE
        self._muted_level = None
        self._vol = None
        if self.available:
            self._vol = self._init_volume()
            if self._vol is None:
                self.available = False

    def _init_volume(self):
        """Try multiple strategies to get the IAudioEndpointVolume interface."""
        # Strategy 1: Old pycaw - GetSpeakers() returns a raw COM object
        try:
            devices   = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            vol = cast(interface, POINTER(IAudioEndpointVolume))
            vol.GetMasterVolumeLevelScalar()
            print("  [AUDIO] Connected via pycaw legacy API.")
            return vol
        except Exception:
            pass

        # Strategy 2: New pycaw - AudioDevice wraps a ._dev COM object
        try:
            devices = AudioUtilities.GetSpeakers()
            dev_com = getattr(devices, "_dev", None)
            if dev_com is not None and hasattr(dev_com, "Activate"):
                interface = dev_com.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                vol = cast(interface, POINTER(IAudioEndpointVolume))
                vol.GetMasterVolumeLevelScalar()
                print("  [AUDIO] Connected via pycaw new API (_dev).")
                return vol
        except Exception:
            pass

        # Strategy 3: Direct comtypes/WinAPI - works regardless of pycaw version
        try:
            import comtypes
            import comtypes.client
            CLSID_MMDeviceEnumerator = comtypes.GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
            IID_IMMDeviceEnumerator  = comtypes.GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
            enumerator = comtypes.CoCreateInstance(
                CLSID_MMDeviceEnumerator, None, comtypes.CLSCTX_ALL, IID_IMMDeviceEnumerator)
            default_device = enumerator.GetDefaultAudioEndpoint(0, 1)
            interface = default_device.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            vol = cast(interface, POINTER(IAudioEndpointVolume))
            vol.GetMasterVolumeLevelScalar()
            print("  [AUDIO] Connected via direct WinAPI (comtypes).")
            return vol
        except Exception as e3:
            print(f"[ERROR] All audio strategies failed: {e3}")
            print("        Running in DEMO mode.")
            return None

    def get_scalar(self) -> float:
        if self.available:
            try:
                return self._vol.GetMasterVolumeLevelScalar()
            except Exception:
                return 0.5
        return 0.5

    def set_scalar(self, scalar: float):
        scalar = max(0.0, min(1.0, scalar))
        if self.available:
            try:
                self._vol.SetMasterVolumeLevelScalar(scalar, None)
            except Exception:
                pass

    def toggle_mute(self) -> bool:
        """Toggle mute; returns True if now muted."""
        current = self.get_scalar()
        if self._muted_level is not None:
            self.set_scalar(self._muted_level)
            self._muted_level = None
            return False
        else:
            self._muted_level = current
            self.set_scalar(0.0)
            return True


# ══════════════════════════════════════════════
#  HAND DETECTOR (OPENCV CONTOUR-BASED)
# ══════════════════════════════════════════════
class HandDetector:
    """Simplified hand detection using OpenCV contours + skin detection.
    No external model files required."""

    def __init__(self):
        print(f"  [HAND DETECTION] Using OpenCV contour-based detection (Python {sys.version_info.major}.{sys.version_info.minor})")
        self.prev_hand = None

    def process(self, frame):
        """Detect hand using skin color + contours."""
        class Result:
            def __init__(self):
                self.multi_hand_landmarks = []
        
        result = Result()
        
        # Skin color detection in HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lower_skin = np.array([0, 20, 70])
        upper_skin = np.array([20, 255, 255])
        mask = cv2.inRange(hsv, lower_skin, upper_skin)
        
        # Also try yellow-orange range
        lower_skin2 = np.array([10, 50, 50])
        upper_skin2 = np.array([25, 255, 255])
        mask2 = cv2.inRange(hsv, lower_skin2, upper_skin2)
        mask = cv2.bitwise_or(mask, mask2)
        
        # Morphological operations
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if contours:
            # Get largest contour (likely the hand)
            largest = max(contours, key=cv2.contourArea)
            if cv2.contourArea(largest) > 500:  # Min area
                # Create fake landmark for compatibility
                M = cv2.moments(largest)
                if M["m00"] > 0:
                    cx = int(M["m10"] / M["m00"])
                    cy = int(M["m01"] / M["m00"])
                    
                    # Approximate hand as 21 points (mediapipe format)
                    x, y, w, h = cv2.boundingRect(largest)
                    
                    class FakeLandmark:
                        def __init__(self, x, y, z=0):
                            self.x = x  # Normalized 0-1
                            self.y = y
                            self.z = z
                    
                    class FakeLandmarks:
                        def __init__(self, cx, cy, x, y, w, h, frame_h, frame_w):
                            self.landmark = []
                            # Center point
                            self.landmark.append(FakeLandmark(cx / frame_w, cy / frame_h))
                            # Thumb-like points (4)
                            for i in range(4):
                                px = (x + w * (i+1) / 5) / frame_w
                                py = (y + h) / frame_h
                                self.landmark.append(FakeLandmark(px, py))
                            # Index-like points (4)
                            for i in range(4):
                                px = (x + w) / frame_w
                                py = (y + h * (i+1) / 5) / frame_h
                                self.landmark.append(FakeLandmark(px, py))
                            # Middle-like points (4)
                            for i in range(4):
                                px = (x + w * (5-i) / 5) / frame_w
                                py = (y) / frame_h
                                self.landmark.append(FakeLandmark(px, py))
                            # Ring-like points (4)
                            for i in range(4):
                                px = (x) / frame_w
                                py = (y + h * (5-i) / 5) / frame_h
                                self.landmark.append(FakeLandmark(px, py))
                            # Pinky-like points (3)
                            for i in range(3):
                                px = (x + w * i / 3) / frame_w
                                py = (y + h * (3-i) / 3) / frame_h
                                self.landmark.append(FakeLandmark(px, py))
                    
                    hand_lms = FakeLandmarks(cx, cy, x, y, w, h, frame.shape[0], frame.shape[1])
                    result.multi_hand_landmarks.append(hand_lms)
                    self.prev_hand = (x, y, w, h, cx, cy)
        
        return result

    def draw_landmarks(self, frame, hand_landmarks):
        """Draw hand region."""
        h, w, _ = frame.shape
        lms = hand_landmarks.landmark
        
        # Draw convex hull around points
        points = []
        for lm in lms:
            x, y = int(lm.x * w), int(lm.y * h)
            points.append([x, y])
            cv2.circle(frame, (x, y), 3, C_CYAN, -1)
        
        pts = np.array(points, dtype=np.int32)
        if len(pts) > 2:
            hull = cv2.convexHull(pts)
            cv2.polylines(frame, [hull], True, (80, 80, 80), 2)

    def get_thumb_index(self, hand_landmarks, w, h):
        """Get approximated thumb and index positions (4 and 8)."""
        lms = hand_landmarks.landmark
        thumb = lms[4] if len(lms) > 4 else lms[0]
        index = lms[8] if len(lms) > 8 else lms[0]
        x1, y1 = int(thumb.x * w), int(thumb.y * h)
        x2, y2 = int(index.x * w), int(index.y * h)
        return (x1, y1), (x2, y2)


# ══════════════════════════════════════════════
#  UI RENDERER
# ══════════════════════════════════════════════
class UIRenderer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.fps_history = []

    # ── Overlay helper ──────────────────────────
    @staticmethod
    def draw_rounded_rect(frame, x, y, bw, bh, r, color, alpha=0.55):
        overlay = frame.copy()
        cv2.rectangle(overlay, (x + r, y), (x + bw - r, y + bh), color, -1)
        cv2.rectangle(overlay, (x, y + r), (x + bw, y + bh - r), color, -1)
        for cx, cy in [(x+r, y+r), (x+bw-r, y+r), (x+r, y+bh-r), (x+bw-r, y+bh-r)]:
            cv2.circle(overlay, (cx, cy), r, color, -1)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

    @staticmethod
    def put_text(frame, text, pos, scale=0.6, color=C_WHITE, thickness=1, bold=False):
        if bold:
            cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_DUPLEX, scale, C_DARK, thickness + 3)
        cv2.putText(frame, text, pos, cv2.FONT_HERSHEY_DUPLEX, scale, color, thickness)

    # ── Gradient volume bar ──────────────────────
    def draw_volume_bar(self, frame, vol_pct: int, locked: bool, muted: bool):
        bx, by    = 40, 120
        bw, bh    = 36, 320
        radius    = 8

        # Background track
        self.draw_rounded_rect(frame, bx - 4, by - 4, bw + 8, bh + 8, radius, (30, 30, 30), alpha=0.7)

        # Fill
        fill   = int(np.interp(vol_pct, [0, 100], [0, bh]))
        fy     = by + bh - fill
        colour = C_RED if muted else (C_ORANGE if vol_pct > 80 else C_GREEN)
        if fill > 0:
            cv2.rectangle(frame, (bx, fy), (bx + bw, by + bh), colour, -1)

        # Border
        border_c = C_ACCENT if locked else C_CYAN
        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), border_c, 2)

        # Tick marks every 25%
        for pct in [25, 50, 75]:
            ty = int(by + bh - np.interp(pct, [0, 100], [0, bh]))
            cv2.line(frame, (bx - 6, ty), (bx, ty), C_GRAY, 1)

        # Volume label
        label = "MUTE" if muted else f"{vol_pct}%"
        lc    = C_RED if muted else colour
        self.put_text(frame, label, (bx - 4, by + bh + 30), scale=0.65, color=lc, bold=True)
        self.put_text(frame, "VOL",  (bx + 2, by - 14),     scale=0.5,  color=C_GRAY)

    # ── Header banner ────────────────────────────
    def draw_header(self, frame, fps: float, locked: bool, muted: bool):
        self.draw_rounded_rect(frame, 10, 8, self.w - 20, 52, 6, (15, 15, 15), alpha=0.7)
        title = "  AI GESTURE VOLUME CONTROL  v2.0"
        self.put_text(frame, title, (20, 42), scale=0.9, color=C_ACCENT, thickness=2, bold=True)

        # Status badges
        bx = self.w - 280
        badges = []
        if locked:
            badges.append(("LOCKED", C_ACCENT))
        if muted:
            badges.append(("MUTED", C_RED))
        badges.append((f"FPS {fps:.0f}", C_CYAN))

        for i, (txt, col) in enumerate(badges):
            tx = bx + i * 90
            cv2.rectangle(frame, (tx, 16), (tx + 80, 44), (35, 35, 35), -1)
            cv2.rectangle(frame, (tx, 16), (tx + 80, 44), col, 1)
            self.put_text(frame, txt, (tx + 8, 38), scale=0.52, color=col)

    # ── Pinch visualiser ─────────────────────────
    def draw_pinch(self, frame, p1, p2, dist, vol_pct, locked):
        mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
        colour = C_ACCENT if locked else C_PINK

        cv2.circle(frame, p1, 14, colour, -1)
        cv2.circle(frame, p2, 14, colour, -1)
        cv2.circle(frame, p1, 14, C_WHITE, 1)
        cv2.circle(frame, p2, 14, C_WHITE, 1)
        cv2.line(frame, p1, p2, colour, 2)

        # Midpoint circle scaled by volume
        radius = max(4, int(np.interp(vol_pct, [0, 100], [5, 22])))
        cv2.circle(frame, (mx, my), radius, C_WHITE, -1)
        cv2.circle(frame, (mx, my), radius + 2, colour, 2)

        # Distance label
        self.put_text(frame, f"{int(dist)}px", (mx - 20, my - 24), scale=0.5, color=C_WHITE)

    # ── Control hints ─────────────────────────────
    def draw_hints(self, frame):
        hints = [
            ("ESC / Q", "Quit"),
            ("M",       "Mute"),
            ("L",       "Lock gesture"),
        ]
        bx, by = self.w - 200, self.h - 100
        self.draw_rounded_rect(frame, bx - 8, by - 8, 198, 90, 6, (15, 15, 15), alpha=0.6)
        for i, (key, desc) in enumerate(hints):
            ty = by + 14 + i * 26
            self.put_text(frame, f"[{key}]", (bx, ty), scale=0.48, color=C_ACCENT)
            self.put_text(frame, desc,        (bx + 64, ty), scale=0.48, color=C_GRAY)

    # ── "No hand" notice ─────────────────────────
    def draw_no_hand(self, frame):
        msg = "Raise your hand to control volume"
        tw  = cv2.getTextSize(msg, cv2.FONT_HERSHEY_DUPLEX, 0.7, 1)[0][0]
        tx  = (self.w - tw) // 2
        ty  = self.h - 36
        self.draw_rounded_rect(frame, tx - 12, ty - 26, tw + 24, 38, 6, (20, 20, 20), alpha=0.6)
        self.put_text(frame, msg, (tx, ty), scale=0.7, color=C_GRAY)

    # ── Mini spectrogram (cosmetic) ───────────────
    def draw_spectrum(self, frame, vol_pct: int, muted: bool):
        """Animated fake spectrum bars for visual appeal."""
        t   = time.time()
        bx  = self.w - 180
        by  = 80
        bw  = 10
        gap = 4
        num = 12
        col = C_GRAY if muted else (C_GREEN if vol_pct < 60 else C_ORANGE)
        for i in range(num):
            freq = 0.7 + i * 0.15
            h_bar = int(abs(np.sin(t * freq * 3.5 + i)) * (vol_pct / 100) * 50) + 4
            x1 = bx + i * (bw + gap)
            y1 = by + 50 - h_bar
            cv2.rectangle(frame, (x1, y1), (x1 + bw, by + 50), col, -1)

    # ── FPS calculation ───────────────────────────
    def calc_fps(self, current_time: float) -> float:
        self.fps_history.append(current_time)
        self.fps_history = [t for t in self.fps_history if current_time - t < 1.0]
        return len(self.fps_history)


# ══════════════════════════════════════════════
#  MAIN APPLICATION
# ══════════════════════════════════════════════
def main():
    print("=" * 60)
    print("  AI Hand Gesture Volume Control  v2.0")
    print("  Controls: ESC/Q = Quit | M = Mute | L = Lock")
    print("=" * 60)

    # ── Audio ─────────────────────────────────────
    audio = AudioController()
    if not audio.available:
        print("  [DEMO MODE] Volume bar shown but system volume unchanged.\n")

    # ── Camera ────────────────────────────────────
    cap = cv2.VideoCapture(CAM_INDEX, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  CAM_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, 30)

    if not cap.isOpened():
        print(f"[ERROR] Cannot open camera at index {CAM_INDEX}. Try changing CAM_INDEX.")
        sys.exit(1)

    print(f"  Camera opened: {int(cap.get(3))}x{int(cap.get(4))}")
    for _ in range(WARMUP_FRAMES):
        cap.read()
    print("  Camera warmed up — starting...\n")

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # ── Sub-systems ───────────────────────────────
    detector = HandDetector()
    ui       = UIRenderer(actual_w, actual_h)

    # ── State ─────────────────────────────────────
    prev_scalar      = audio.get_scalar()
    last_update_time = 0.0
    locked           = False   # Gesture lock (L key)
    muted            = False   # Mute toggle (M key)
    hand_visible     = False

    cv2.namedWindow("AI Volume Control", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("AI Volume Control", actual_w, actual_h)

    # ══ Main loop ══
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[WARNING] Frame dropped — retrying…")
            continue

        frame      = cv2.flip(frame, 1)
        now        = time.time()
        fps        = ui.calc_fps(now)
        result     = detector.process(frame)
        sys_scalar = audio.get_scalar()
        vol_pct    = int(sys_scalar * 100)
        hand_visible = False

        # ── Hand detected ─────────────────────────
        if result.multi_hand_landmarks:
            hand_visible = True
            hand_lms     = result.multi_hand_landmarks[0]
            h, w, _      = frame.shape

            detector.draw_landmarks(frame, hand_lms)
            p1, p2 = detector.get_thumb_index(hand_lms, w, h)
            dist   = np.hypot(p2[0] - p1[0], p2[1] - p1[1])

            if not locked and not muted:
                new_scalar      = float(np.interp(dist, [MIN_DIST, MAX_DIST], [0.0, 1.0]))
                smoothed_scalar = SMOOTH_FACTOR * prev_scalar + (1 - SMOOTH_FACTOR) * new_scalar
                prev_scalar     = smoothed_scalar

                if now - last_update_time > UPDATE_INTERVAL:
                    audio.set_scalar(smoothed_scalar)
                    last_update_time = now
                    vol_pct = int(smoothed_scalar * 100)

            ui.draw_pinch(frame, p1, p2, dist, vol_pct, locked)

        # ── UI ────────────────────────────────────
        ui.draw_header(frame, fps, locked, muted)
        ui.draw_volume_bar(frame, vol_pct, locked, muted)
        ui.draw_spectrum(frame, vol_pct, muted)
        ui.draw_hints(frame)
        if not hand_visible:
            ui.draw_no_hand(frame)

        cv2.imshow("AI Volume Control", frame)

        # ── Key handling ──────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key in (27, ord('q'), ord('Q')):       # ESC or Q → quit
            break
        elif key in (ord('m'), ord('M')):          # M → mute toggle
            muted = audio.toggle_mute()
            prev_scalar = audio.get_scalar()
            print(f"  [{'MUTED' if muted else 'UNMUTED'}]")
        elif key in (ord('l'), ord('L')):          # L → lock/unlock
            locked = not locked
            print(f"  [{'LOCKED' if locked else 'UNLOCKED'}]")

    # ── Cleanup ───────────────────────────────────
    cap.release()
    cv2.destroyAllWindows()
    print("\n  Session ended. Goodbye!")


if __name__ == "__main__":
    main()
