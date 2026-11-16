import numpy as np 
import cv2


def detect_edges(img: np.ndarray) -> np.ndarray:
    result=cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    result=cv2.Canny(result, 30, 70)
    return result