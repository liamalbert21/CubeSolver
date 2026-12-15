import numpy as np
import cv2
import kociemba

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
SIDE_LENGTH = 25

KEY_ESC = 27
KEY_ENTER = 13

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


@dataclass
class Box:
    x: int
    y: int
    width: int
    height: int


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


FACELET_RESET = ("", "", "", "", "", "")

# Established orientation: White U, Green F
FACELET_MAP = {
    Color.GREEN  : FaceletMetadata(2, "F"),
    Color.WHITE  : FaceletMetadata(0, "U"),
    Color.ORANGE : FaceletMetadata(4, "L"),
    Color.RED    : FaceletMetadata(1, "R"),
    Color.YELLOW : FaceletMetadata(3, "D"),
    Color.BLUE   : FaceletMetadata(5, "B")
}


def extract_face_colors(frame, box):
    assert box.width == box.height

    CELL_DIM = box.width // 9
    colors = []

    for y in range(3):
        for x in range(3):
            start = (
                box.x + CELL_DIM * (1 + 3 * x),
                box.y + CELL_DIM * (1 + 3 * y)
            )
            crop = frame[
                int(start[1]):int(start[1] + CELL_DIM),
                int(start[0]):int(start[0] + CELL_DIM)
            ]
            crop = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)

            # Flatten the crop to a 1D array of pixels
            crop_flattened = crop.reshape(-1, 3)

            cluster = KMeans(n_clusters=1)
            count_metadata = Counter(cluster.fit_predict(crop_flattened))
            estimate = cluster.cluster_centers_[count_metadata.most_common(1)[0][0]]
            colors.append(estimate)

            if __debug__:
                print(estimate)

    return colors


def get_normalized_colors(colors):
    norms = []

    for color in colors:
        optimal = 765   # 255 * 3
        result: Color

        for contest, x in enumerate(THRESHOLDS):
            diff = abs(color[0] - x[0]) + abs(color[1] - x[1]) + abs(color[2] - x[2])
            if diff < optimal:
                result = Color(contest)
                optimal = diff

        norms.append(result)

    return norms
            

def get_faclet_encoding(norm_colors):
    assert len(norm_colors) == 9
    center = norm_colors[4]
    result = "".join([FACELET_MAP[color].char for color in norm_colors])
    return center, result


source = cv2.VideoCapture(0)
if not source.isOpened():
    print("ERROR: Failed to open camera app!")
    exit()

cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
cv2.resizeWindow(WINDOW_NAME, SCREEN_WIDTH, SCREEN_HEIGHT)

facelets = FACELET_RESET
face_count = 0

corners = (
    (50, 150),
    (25, 250),
    (150, 225),
    (110, 325),
    (225, 340),
    (300, 140),
    (350, 240),
    (135, 415),
    (235, 425)
)

while True:
    ret, frame = source.read()
    if not ret:
        break

    for C in corners:
        cv2.rectangle(
            frame,
            np.array((C[0], C[1]), np.uint16), 
            np.array((C[0] + SIDE_LENGTH, C[1] + SIDE_LENGTH), np.uint16),
            FOREGROUND_COLOR_BGR, 
            SHAPE_THICKNESS
        )

    key = cv2.waitKey(1)
    if key == KEY_ENTER:
        '''
        rgb_extracted = extract_face_colors(frame, box)
        colors = get_normalized_colors(rgb_extracted)
        center, result = get_faclet_encoding(colors)

        facelets[FACELET_MAP[center].idx] = result
        face_count += 1

        if __debug__:
            print(f"\n{[x.name for x in colors]}\n")

        if face_count == 6:
            solution = kociemba.solve("".join(facelets))

            # Do something with the solution

            facelets = FACELET_RESET
            face_count = 0

        '''
        print("You pressed the enter key, faggot!")

    elif key == KEY_ESC:
        break

    cv2.imshow(WINDOW_NAME, frame)

source.release()
cv2.destroyWindow(WINDOW_NAME)
