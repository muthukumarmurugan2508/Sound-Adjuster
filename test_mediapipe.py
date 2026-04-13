try:
    from mediapipe import solutions
    print('Direct import works!')
    print('Has hands:', hasattr(solutions, 'hands'))
except ImportError as e:
    print('Import error:', e)

try:
    import mediapipe as mp
    print('mp.solutions:', hasattr(mp, 'solutions'))
    import mediapipe.solutions
    print('mediapipe.solutions imported directly')
except Exception as e:
    print('Error:', e)
