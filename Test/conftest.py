import os

# Use a dedicated database for tests unless the environment already picks one
# (the CI workflow sets DB_NAME for its throwaway MySQL service).
os.environ.setdefault("DB_NAME", "image_api_test")

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from slowapi.errors import RateLimitExceeded

from routers.image_router import limiter, router



class FakeImageService:
    def __init__(self):
        self.calls = []
        self.error = None

    def process(self, contents, processing_type, filename):
        self.calls.append((contents, processing_type, filename))

        if self.error is not None:
            raise self.error

        return b"processed-image"


@pytest.fixture
def fake_image_service():
    return FakeImageService()


@pytest.fixture
def client(fake_image_service):
    app = FastAPI()
    app.state.limiter = limiter
    app.state.image_service = fake_image_service
    app.include_router(router)

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content={"detail": "Too many requests."},
        )

    limiter.reset()

    with TestClient(app) as test_client:
        yield test_client

    limiter.reset()