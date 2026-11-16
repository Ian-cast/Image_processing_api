import numpy as np 
import cv2


def negative(img: np.ndarray) -> np.ndarray:
    return cv2.bitwise_not(img)