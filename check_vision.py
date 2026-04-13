from mediapipe import tasks
print("Tasks dir:", dir(tasks))
print("\nTrying to access vision:")
try:
    vision_module = tasks.vision
    print("Got vision:", vision_module)
    print("Vision dir:", [x for x in dir(vision_module) if not x.startswith('_')])
except AttributeError as e:
    print("AttributeError:", e)
