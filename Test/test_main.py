from fastapi.testclient import TestClient
from PIL import Image
import pytest
import io
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from main import app, limiter, RATE_LIMIT
from services.image_service import MAX_UPLOAD_BYTES, MAX_IMAGE_PIXELS
client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_rate_limiter():
    limiter.reset() 
    yield

def create_test_image():
    img = Image.new("RGB", (100, 100), color="blue")
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}

def test_process_image_grayscale():
    test_image = create_test_image()
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": ("test.jpg", test_image, "image/jpeg")}
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"


def test_process_image_invalid_format():
    fake_file = io.BytesIO(b"this is not a real image")
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": ("fake.txt", fake_file, "text/plain")}
    )
    assert response.status_code == 415
    assert "detail" in response.json()


def test_process_image_empty_file():
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")}
    )
    assert response.status_code == 400

def test_process_image_long_filename():
    test_image = create_test_image()
    long_name = "a" * 300 + ".jpg"
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": (long_name, test_image, "image/jpeg")}
    )
    assert response.status_code == 200

def test_process_image_file_too_large():
    big_file = io.BytesIO(b"0" * (MAX_UPLOAD_BYTES + 1))
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": ("big.jpg", big_file, "image/jpeg")}
    )
    assert response.status_code == 413


def test_process_image_too_many_pixels():
    side = int(MAX_IMAGE_PIXELS ** 0.5) + 1
    img = Image.new("1", (side, side))  # 1-bit image: many pixels, tiny file
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={"file": ("huge.png", buf, "image/png")}
    )
    assert response.status_code == 422

def test_rate_limit_returns_429():
    allowed = int(RATE_LIMIT.split("/")[0])
    statuses = []
    for _ in range(allowed + 1):
        response = client.post(
            "/process_image?processing_type=Grayscale",
            files={"file": ("empty.jpg", io.BytesIO(b""), "image/jpeg")}
        )
        statuses.append(response.status_code)
    assert statuses[:-1] == [400] * allowed
    assert statuses[-1] == 429