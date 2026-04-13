import urllib.request
import os
import ssl

# Create SSL context that doesn't verify certificates (for security-challenged networks)
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker.task"
output_path = "hand_landmarker.task"

print(f"Downloading hand_landmarker model from {url}...")
try:
    urllib.request.urlopen(url, context=ctx)  # Test connection
    urllib.request.urlretrieve(url, output_path, context=ctx)
    print(f"✓ Downloaded successfully to {os.path.abspath(output_path)}")
    print(f"  Size: {os.path.getsize(output_path)} bytes")
except Exception as e:
    print(f"Error downloading: {e}")
    print("Trying alternative sources...")
