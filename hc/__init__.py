"""Hand Control package: gesture recognition, the action engine and the HUD."""

from .config import DEFAULTS, load, save
from .engine import GestureEngine
from .gestures import GESTURES, BY_NAME, Detection, detect

__all__ = ["DEFAULTS", "load", "save", "GestureEngine", "GESTURES", "BY_NAME",
           "Detection", "detect"]
__version__ = "2.0.0"
