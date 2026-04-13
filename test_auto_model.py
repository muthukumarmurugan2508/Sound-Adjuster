from mediapipe import tasks
import traceback

try:
    vision_module = tasks.vision
    print("Creating BaseOptions...")
    # Try without model_asset_path - might auto-download
    base_options = tasks.BaseOptions()
    
    print("Creating HandLandmarkerOptions...")
    options = vision_module.HandLandmarkerOptions(
        base_options=base_options,
        num_hands=1,
        min_hand_detection_confidence=0.75,
        min_hand_presence_confidence=0.75
    )
    
    print("Creating HandLandmarker...")
    landmarker = vision_module.HandLandmarker.create_from_options(options)
    print("✓ Success! HandLandmarker created without explicit model path")
except Exception as e:
    print(f"✗ Failed: {type(e).__name__}")
    print(f"  Message: {e}")
    traceback.print_exc()
