import urllib.request
import os
import socket

# Set socket timeout
socket.setdefaulttimeout(10)

# Try multiple model URLs
urls = [
    "https://storage.googleapis.com/mediapipe-models/v1/hand_landmarker.task",
    "https://github.com/google-ai-edge/mediapipe/raw/master/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker.task",
    "https://dl.google.com/mediapipe/v1/hand_landmarker.task",
]

for url in urls:
    output_path = "hand_landmarker.task"
    print(f"Trying: {url}")
    try:
        print(f"  Downloading...")
        urllib.request.urlretrieve(url, output_path)
        size = os.path.getsize(output_path)
        if size > 1000000:  # At least 1MB
            print(f"  ✓ Success! Downloaded {size} bytes")
            break
        else:
            print(f"  File too small ({size} bytes), trying next URL...")
            os.remove(output_path)
    except Exception as e:
        print(f"  Failed: {type(e).__name__}: {e}")
else:
    print("\n❌ Could not download model from any source")
