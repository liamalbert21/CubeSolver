from transmit import Transmit

import numpy as np
import cv2
import kociemba
import serial
import sys
from enum import StrEnum

from math import sqrt
from enum import Enum
from dataclasses import dataclass
from sklearn.cluster import KMeans
from collections import Counter

WINDOW_NAME = "Cube Color Extractor"
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

FOREGROUND_COLOR_BGR = (0, 0, 255)
SHAPE_THICKNESS = 3
SIDE_LENGTH = SCREEN_WIDTH / 2.5

# From experiment
TARGET_RED    = (186,  59,  39)
TARGET_ORANGE = (227, 124,  38)
TARGET_YELLOW = (182, 167,  25)
TARGET_GREEN  = ( 42, 154,  68)
TARGET_BLUE   = ( 49, 105, 202)
TARGET_WHITE  = (174, 180, 232)

THRESHOLDS = (
    TARGET_RED,
    TARGET_ORANGE,
    TARGET_YELLOW,
    TARGET_GREEN,
    TARGET_BLUE,
    TARGET_WHITE
)

class Color(Enum):
    RED = 0
    ORANGE = 1
    YELLOW = 2
    GREEN = 3
    BLUE = 4
    WHITE = 5

@dataclass
class FaceletMetadata:
    idx: int
    char: str

ctoi = {
    Color.GREEN  : 2,
    Color.WHITE  : 0,
    Color.ORANGE : 4,
    Color.RED    : 1,
    Color.YELLOW : 3,
    Color.BLUE   : 5
}

itoc = (
    Color.WHITE,
    Color.RED,
    Color.GREEN,
    Color.YELLOW,
    Color.ORANGE,
    Color.BLUE
)

# Established orientation: White U, Green F
# We observe the cube with the green side in view to the left
FACE_MAP = {
    Color.GREEN  : FaceletMetadata(2, "F"),
    Color.WHITE  : FaceletMetadata(0, "U"),
    Color.ORANGE : FaceletMetadata(4, "L"),
    Color.RED    : FaceletMetadata(1, "R"),
    Color.YELLOW : FaceletMetadata(3, "D"),
    Color.BLUE   : FaceletMetadata(5, "B")
}

colors = [[None for _ in range(9)] for _ in range(6)]

# Top-left facelet of the green side is F1
# Take snapshots AFTER the rotate command is executed
COLOR_EXTRACTION_COMMANDS = (
    (None, "U8F2U9F3R1U6R2F6R4", "L") # Initial read
    ("SGC", "L6F4L3F1U7", "L"),      # Snap left and middle-top facelets 2 times, ignoring dupes
    ("SGC", "D2F8D1F7L9", "L"),      # ...
    ("SGC", "R7F9D3", "U"),          # Snap middle cube
    ("SGC", None, None),             # Original position

    ("SGR", "B1U3R3B4R6", "U"),      # Snap right and middle-top facelets 2 times, ignoring dupes
    ("SGR", "D9B7R9D6R8", "U"),      # ...
    ("SG2", None, None),             # Original position
 
    ("SW2", "U2B2U1B3L1U4L2", "L"),  # Snap top three cubes
    ("SW2", None, None),

    # Now the last 9 "corner" facelets that are opposite to the camera are needed
    ("SO2", None, None),
    ("SGC", "L4B6L7B9D7", "L"),      # Snap two cubes in the top-left
    ("SGR", None, None),
    ("SWR", "D4L8", "L"),            # Snap leftmost facelet
    ("SWC", None, None),
    ("SO2", None, None),

    ("SB2", None, None),
    ("SWC", "D8B8", "R"),            # Snap rightmost facelets
    ("SWR", None, None), 
    ("SB2", None, None)
)

start_codes = {
    "L": 0,
    "U": 2,
    "R": 5,
}

# Define experimentally
corners = ((), (), (), (), (), (), (), (), ())

def populate_facelet_data(frame, sides, start_code):
    start = start_codes[start_code]
    end = start + len(sides) / 2
    cell_dim: int

    for i in range(start, end):
        C = corners[i]
        crop = frame[C[0]:C[0] + cell_dim, C[1]:C[1] + cell_dim]
        crop_flattened = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)

        cluster = KMeans(n_clusters=1)
        count = Counter(cluster.fit_predict(crop_flattened))
        estimate = cluster.cluster_centers_[count.most_common(1)[0][0]]

        facelet = sides[i * 2:i * 2 + 1]
        side, pos = facelet[0], facelet[1]
        colors[FACE_MAP[side].idx][pos] = estimate

        print(estimate)

def get_normalized_colors():
    norms = []

    for side in colors:
        for color in side:
            optimal = 765   # 255 * 3
            result: Color

            for idx, thresh in enumerate(THRESHOLDS):
                diff = abs(color[0] - thresh[0]) + abs(color[1] - thresh[1]) + abs(color[2] - thresh[2])
                if diff < optimal:
                    result = Color(idx)
                    optimal = diff

            norms.append(result)

    return norms

def encode():
    return "".join([f"{color.char}{color.idx}" for face in colors for color in face])

# Entry point metadata
class ProgramArgs:
    COUNT = 2

    class Index:
        COM_TYPE = 1
        PORT = 2

    class ComType(StrEnum):
        AUTO = "AUTO"
        MANUAL = "MANUAL"

assert len(sys.argv) >= 1 + ProgramArgs.COUNT, \
    "Must pass port communication specifier (manual/auto) and port identifier (e.g. COM0)"

uart: serial.Serial
try:
    uart = serial.Serial(
        port=sys.argv[ProgramArgs.Index.PORT],
        baudrate=115200,
    )
except serial.SerialException as e:
    print(f"ERROR: Failed to open port\nInfo: {e}")

if not uart.is_open:
    uart.open()

source = cv2.VideoCapture(0)
if not source.isOpened():
    print("ERROR: Failed to open camera app!")
    exit()

cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
cv2.resizeWindow(WINDOW_NAME, SCREEN_WIDTH, SCREEN_HEIGHT)

capture_faces = True
code_length = len(COLOR_EXTRACTION_COMMANDS)
instr_ptr = 0

while True:
    ret, frame = source.read()
    if not ret:
        break

    if capture_faces and instr_ptr < code_length:
        instr = COLOR_EXTRACTION_COMMANDS[instr_ptr]
        if instr[0]:
            command = Transmit.Command(instr, Transmit.Command.DO_VALIDATE)
            Transmit.auto(command, uart)

        populate_facelet_data(frame, instr[1], instr[2])
        instr_ptr += 1

    if instr_ptr == code_length:
        capture_faces = False
        solution = kociemba.solve(encode())


    cv2.imshow(WINDOW_NAME, frame)

source.release()
cv2.destroyWindow(WINDOW_NAME)
print("Communication terminated!")
