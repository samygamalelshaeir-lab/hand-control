"""Hand landmarks captured from real photographs.

Each sample is the 21 points MediaPipe Hands 0.10.21 reported for one real
photo, normalised the way MediaPipe reports them, with the image size so the
detector can turn them back into pixels. The photos are not stored in the repo,
only these numbers; the file name says which picture each one came from.

They are here because the synthetic geometry in hand_geometry.py is tidy: a
closed fist there has the thumb tucked across the palm, which is not how most
people make a fist. The fist sample below is a real one with the thumb resting
along the outside of the fingers, and it is the reason the detector now checks
whether the thumb actually reaches past the knuckles.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RealHand:
    photo: str          # file name on Wikimedia Commons
    width: int
    height: int
    points: tuple[tuple[float, float], ...]
    expected: str | None  # the gesture the app must read from it


SAMPLES: tuple[RealHand, ...] = (
    RealHand(
        photo="Fist 2.jpg",
        width=960, height=1280,
        expected="fist",
        points=(
            (0.68104, 0.68970), (0.73586, 0.51259), (0.59912, 0.27708),
            (0.31330, 0.19160), (0.14150, 0.25436), (0.45236, 0.24238),
            (0.22969, 0.18004), (0.34370, 0.27896), (0.43246, 0.31741),
            (0.37773, 0.36213), (0.16221, 0.33320), (0.36460, 0.41673),
            (0.44188, 0.41284), (0.31300, 0.46281), (0.13921, 0.45317),
            (0.34974, 0.52404), (0.42863, 0.51561), (0.24450, 0.57055),
            (0.14990, 0.56175), (0.30947, 0.61298), (0.37936, 0.60850),
        ),
    ),
    RealHand(
        photo="Thumb up.JPG",
        width=1280, height=1280,
        expected="thumb_up",
        points=(
            (0.29682, 0.73815), (0.30758, 0.55073), (0.36589, 0.37357),
            (0.42976, 0.21638), (0.42726, 0.10532), (0.59142, 0.42074),
            (0.73620, 0.42290), (0.61345, 0.47829), (0.52317, 0.49105),
            (0.63089, 0.52507), (0.76109, 0.52470), (0.60406, 0.56530),
            (0.52714, 0.55217), (0.63872, 0.62280), (0.74937, 0.62833),
            (0.60862, 0.65106), (0.52901, 0.63904), (0.62216, 0.71654),
            (0.71414, 0.72084), (0.61252, 0.72418), (0.54449, 0.70669),
        ),
    ),
    RealHand(
        photo="Jempol Ngadep Bawah (cropped).jpg",
        width=1280, height=1547,
        expected="thumb_down",
        points=(
            (0.80353, 0.33903), (0.67920, 0.50834), (0.55148, 0.64953),
            (0.47188, 0.79044), (0.44343, 0.90461), (0.38524, 0.52318),
            (0.15818, 0.54102), (0.24387, 0.55284), (0.33038, 0.55182),
            (0.36051, 0.39984), (0.17746, 0.44952), (0.25704, 0.46742),
            (0.32714, 0.45853), (0.36138, 0.29530), (0.20419, 0.35766),
            (0.26326, 0.37475), (0.33793, 0.36751), (0.36992, 0.21231),
            (0.22970, 0.27233), (0.27983, 0.29466), (0.34000, 0.28709),
        ),
    ),
    RealHand(
        photo="Open Palm of the Left Hand, Fingers.jpg",
        width=960, height=720,
        expected="palm",
        points=(
            (0.19564, 0.93545), (0.09650, 0.73409), (0.11358, 0.49298),
            (0.14340, 0.30823), (0.13981, 0.13160), (0.41862, 0.41614),
            (0.58825, 0.26689), (0.68991, 0.17103), (0.77771, 0.09073),
            (0.49400, 0.52582), (0.68882, 0.36777), (0.80643, 0.26041),
            (0.90625, 0.16636), (0.53507, 0.66478), (0.70854, 0.51410),
            (0.82203, 0.41667), (0.92276, 0.32051), (0.55353, 0.81774),
            (0.68326, 0.71249), (0.77009, 0.63183), (0.85185, 0.54288),
        ),
    ),
    RealHand(
        photo="Havana - Cuba - Man giving a V sign - 1326.jpg",
        width=960, height=640,
        expected="two_fingers",
        points=(
            (0.37420, 0.53949), (0.41622, 0.53429), (0.44759, 0.49432),
            (0.44610, 0.44482), (0.42678, 0.39706), (0.47686, 0.37209),
            (0.51627, 0.30578), (0.53753, 0.25979), (0.55518, 0.21775),
            (0.44153, 0.34844), (0.45779, 0.26734), (0.46446, 0.20946),
            (0.46928, 0.16049), (0.40367, 0.35150), (0.40296, 0.30741),
            (0.39921, 0.37058), (0.39710, 0.42104), (0.36573, 0.37072),
            (0.36411, 0.32595), (0.36535, 0.36682), (0.36791, 0.40698),
        ),
    ),
)
