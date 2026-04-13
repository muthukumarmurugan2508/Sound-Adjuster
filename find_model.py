import os
import mediapipe as mp

mp_path = os.path.dirname(mp.__file__)
print("MediaPipe path:", mp_path)

# Search for hand_landmarker files
for root, dirs, files in os.walk(mp_path):
    for file in files:
        if 'hand' in file.lower() and '.task' in file:
            full_path = os.path.join(root, file)
            print(f"Found: {full_path}")
    # Limit depth
    if root.count(os.sep) - mp_path.count(os.sep) > 4:
        del dirs[:]
