import io
import pytest

from schemas import ProcessingType
from routers.image_router import RATE_LIMIT
from exceptions import (
    EmptyFileError,
    EncodingError,
    FileTooLargeError,
    ImageTooLargeError,
    InvalidImageError,
)

def test_process_image_calls_service_and_returns_result(
    client,
    fake_image_service,
):
    contents = b"test upload"

    response = client.post(
        "/process_image?processing_type=Negative",
        files={
            "file": (
                "sample.png",
                io.BytesIO(contents),
                "image/png",
            )
        },
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.content == b"processed-image"
    assert fake_image_service.calls == [
        (contents, ProcessingType.negative, "sample.png")
    ]

@pytest.mark.parametrize(
    ("error_type", "expected_status"),
    [
        (EmptyFileError, 400),
        (FileTooLargeError, 413),
        (InvalidImageError, 415),
        (ImageTooLargeError, 422),
        (EncodingError, 500),
    ],
)
def test_service_errors_are_translated_to_http(
    client,
    fake_image_service,
    error_type,
    expected_status,
):
    fake_image_service.error = error_type()

    response = client.post(
        "/process_image?processing_type=Grayscale",
        files={
            "file": (
                "sample.jpg",
                io.BytesIO(b"test"),
                "image/jpeg",
            )
        },
    )

    assert response.status_code == expected_status
    assert "detail" in response.json()

def test_rate_limit_returns_429(client):
    allowed = int(RATE_LIMIT.split("/")[0])
    statuses = []

    for _ in range(allowed + 1):
        response = client.post(
            "/process_image?processing_type=Grayscale",
            files={
                "file": (
                    "sample.jpg",
                    io.BytesIO(b"test"),
                    "image/jpeg",
                )
            },
        )
        statuses.append(response.status_code)

    assert statuses == [200] * allowed + [429]