import mediapipe as mp
print("MediaPipe version:", mp.__version__)
print("\nTop-level attributes:")
print([x for x in dir(mp) if not x.startswith('_')])

# Try to find hands
try:
    print("\nTrying to access hands...")
    hands = mp.Hands()
    print("mp.Hands() works!")
except Exception as e:
    print(f"mp.Hands() failed: {e}")

# Check if solutions is maybe lazy-loaded
try:
    print("\nChecking solutions after importing hands...")
    _ = mp.Hands
    print("Has solutions now:", hasattr(mp, 'solutions'))
except:
    pass
