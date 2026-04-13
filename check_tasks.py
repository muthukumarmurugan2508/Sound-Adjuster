import mediapipe as mp
print("MediaPipe version:", mp.__version__)
print("Available in mp:", [x for x in dir(mp) if not x.startswith('_')])

try:
    from mediapipe import tasks
    print("\nTasks module available")
    print("Tasks contents:", [x for x in dir(tasks) if not x.startswith('_')])
except Exception as e:
    print("Error importing tasks:", e)
