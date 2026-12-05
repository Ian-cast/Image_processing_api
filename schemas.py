from enum import Enum


class ProcessingType(str, Enum):
    grayscale = "Grayscale"
    negative="Negative"
    edges="Edges"
    face_detection="Face Detection"