try:
    from mediapipe.tasks import vision
    print("vision imported successfully")
except ImportError as e:
    print("Error importing vision:", e)

try:
    from mediapipe.framework.formats import landmark_pb2
    print("landmark_pb2 imported successfully")
except ImportError as e:
    print("Error importing landmark_pb2:", e)

try:
    import mediapipe.framework.formats as formats
    print("formats dir:", [x for x in dir(formats) if not x.startswith('_')])
except Exception as e:
    print("Error with formats:", e)
