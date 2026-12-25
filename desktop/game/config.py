"""Tunable constants shared by all modules."""
from ursina import color

TOTAL_LAPS = 3
ROAD_HALF_WIDTH = 9.0
CAR_RADIUS = 1.15          # each car is two collision circles of this radius
KMH_PER_UNIT = 3.6

# Theme
ACCENT = color.rgb32(255, 184, 0)
NITRO = color.rgb32(0, 200, 255)
PANEL = color.rgba32(12, 16, 28, 215)
TEXT = color.rgb32(240, 244, 255)
MUTED = color.rgb32(150, 160, 185)
GOOD = color.rgb32(70, 220, 120)
BAD = color.rgb32(255, 80, 80)
SKY = color.rgb32(135, 190, 235)

# Selectable cars: top speed (units/s), acceleration, turn rate (deg/s), grip
CAR_MODELS = [
    {"name": "Falcon GT", "color": (220, 40, 45), "top": 54, "accel": 22, "turn": 115, "grip": 7.0},
    {"name": "Viper RS", "color": (30, 170, 90), "top": 51, "accel": 27, "turn": 120, "grip": 7.5},
    {"name": "Comet X", "color": (35, 110, 235), "top": 59, "accel": 19, "turn": 105, "grip": 6.0},
    {"name": "Drift King", "color": (245, 150, 20), "top": 53, "accel": 22, "turn": 140, "grip": 5.0},
]

# Opponents: name, colour, skill (share of top speed/cornering), lane offset
AI_DRIVERS = [
    ("Blaze", (170, 60, 220), 0.87, -4.0),
    ("Nova", (240, 220, 40), 0.84, 4.0),
    ("Ghost", (220, 225, 235), 0.81, 0.0),
]
