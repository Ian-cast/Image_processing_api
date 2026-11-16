from processors.edges import detect_edges
from processors.negative import negative
from processors.grayscale import grayscale
from processors.face_detection import FaceDetector

import numpy as np 
import pytest

@pytest.fixture
def black_img():
    return np.zeros((10,10,3), dtype=np.uint8)

@pytest.fixture
def red_white_img():
    img = np.zeros((10, 10, 3), dtype=np.uint8)
    img[:, :5] = (0, 0, 255)        # mitad izquierda: rojo (BGR)
    img[:, 5:] = (255, 255, 255)    # mitad derecha: blanco
    return img

@pytest.fixture(scope="module")
def detector():
    return FaceDetector("models/deploy.prototxt",
                        "models/res10_300x300_ssd_iter_140000.caffemodel")

def test_negative(red_white_img):
    result = negative(red_white_img)
    assert np.array_equal(negative(result), red_white_img)   
    assert (result[:, :5] == (255, 255, 0)).all()   # rojo → cian
    assert (result[:, 5:] == 0).all() 

def test_edges_solid_img(black_img):
    assert not detect_edges(black_img).any()

def test_edges_border(red_white_img):
    result=detect_edges(red_white_img)
    assert result[:, 3:7].any()        # hay borde cerca de la unión
    assert not result[:, :2].any()     # y ninguno en los extremos
    assert not result[:, 8:].any()       

def test_grayscale(red_white_img):
    result = grayscale(red_white_img)
    assert result.shape == (10,10)
    assert (np.abs(result [:, :5].astype(int) - 76) <=1).all()
    assert (result [:, 5:] == 255).all()

def test_detector_keeps_shape_and_dtype(detector, red_white_img):
    result = detector(red_white_img)
    assert result.shape == (10, 10, 3)
    assert result.dtype == np.uint8

def test_detector_without_detections(red_white_img):
    strict = FaceDetector(
        "models/deploy.prototxt",
        "models/res10_300x300_ssd_iter_140000.caffemodel",
        threshold=1.1,       # imposible superar 1.0: ninguna detección pasa
    )
    before = red_white_img.copy()
    result = strict(red_white_img)
    assert np.array_equal(red_white_img, before)   # la original no se modificó
    assert np.array_equal(result, red_white_img)   # sin caras, la salida es igual