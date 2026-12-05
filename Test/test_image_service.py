from exceptions import (
    EmptyFileError,
    FileTooLargeError, 
    InvalidImageError, 
    ImageTooLargeError,
    EncodingError,
)

import io

import pytest
from PIL import Image

from schemas import ProcessingType
from services.image_service import ImageService, MAX_UPLOAD_BYTES, MAX_IMAGE_PIXELS


class FakeRepo:
    """Repositorio falso: en vez de guardar en MySQL, anota qué le pidieron."""
    def __init__(self):
        self.calls = []

    def log(self, filename, processing_type):
        self.calls.append((filename, processing_type))


def make_image_bytes(width=10, height=10, fmt="PNG"):
    img = Image.new("RGB", (width, height), color="blue")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()

def huge_pixels_bytes():
    side=int(MAX_IMAGE_PIXELS ** 0.5) + 1
    buf = io.BytesIO()
    Image.new("1", (side, side)).save(buf, format="PNG")   # modo "1": 1 bit por píxel, pesa muy poco
    return buf.getvalue()

@pytest.fixture
def repo():
    return FakeRepo()


@pytest.fixture
def service(repo):
    toy_processors = {ptype: (lambda img: img) for ptype in ProcessingType}
    return ImageService(repo, toy_processors)


def test_empty_file_raises(service):
    with pytest.raises(EmptyFileError):
        service.process(b"", ProcessingType.grayscale, "a.png")


def test_empty_file_is_not_logged(service, repo):
    with pytest.raises(EmptyFileError):
        service.process(b"", ProcessingType.grayscale, "a.png")
    assert repo.calls == []


def test_invalid_image_is_not_logged(service, repo):
    with pytest.raises(InvalidImageError):
        service.process(
            b"esto no es una imagen",
            ProcessingType.grayscale,
            "a.png",
        )
    assert repo.calls == []

def test_file_too_large_raises(service, repo):
    with pytest.raises(FileTooLargeError):
        service.process(b"0" * (MAX_UPLOAD_BYTES + 1), ProcessingType.grayscale, "a.png")

def test_too_many_pixels_raises(service, repo):
    with pytest.raises(ImageTooLargeError):
        service.process(huge_pixels_bytes(), ProcessingType.grayscale, "a.png")
    assert repo.calls == []

def test_successful_processing_returns_image_and_logs_it(service, repo):
    result = service.process(
        make_image_bytes(),
        ProcessingType.grayscale,
        "a.png",
    )

    assert result
    assert repo.calls == [("a.png", ProcessingType.grayscale.value)]