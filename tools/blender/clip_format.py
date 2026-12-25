"""One place for the shipped clip format (9.7: 960x720, before that 480x360)."""

SIZE = (960, 720)       # shipped width and height; render.py renders at exactly this size
SCALE = SIZE[0] // 480  # the grip inset in encode.py was laid out for 480x360
CRF_STEPS = (28, 30, 32, 34)  # first one that fits under the cap wins
BYTE_CAP = 400 * 1024   # same limit as ClipAssetsTest
