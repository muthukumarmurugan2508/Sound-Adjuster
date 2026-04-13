from mediapipe import tasks

vision = tasks.vision

# Check HandLandmarkerOptions
print("HandLandmarkerOptions:")
print(dir(vision.HandLandmarkerOptions))

# Check if there's a running_mode parameter
try:
    opts = vision.HandLandmarkerOptions.__init__.__doc__
    print("\n\nHandLandmarkerOptions.__init__ signature:")
    print(opts)
except:
    pass

# Try to see what parameters it accepts
import inspect
try:
    sig = inspect.signature(vision.HandLandmarkerOptions.__init__)
    print("\nParameters:", sig)
except Exception as e:
    print("Error getting signature:", e)
