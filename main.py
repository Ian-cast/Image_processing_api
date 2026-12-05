from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from data_base import engine, SessionLocal
from db_models import Base
from repositories.processed_image_repository import ProcessedImageRepository
from schemas import ProcessingType
from services.image_service import ImageService
from processors.edges import detect_edges
from processors.face_detection import FaceDetector
from processors.grayscale import grayscale
from processors.negative import negative
from routers.image_router import limiter, router as image_router

repository = ProcessedImageRepository(SessionLocal)

face_detector = FaceDetector(
    "models/deploy.prototxt",
    "models/res10_300x300_ssd_iter_140000.caffemodel",
)

image_service = ImageService(
    repo=repository,
    processors={
        ProcessingType.grayscale: grayscale,
        ProcessingType.negative: negative,
        ProcessingType.edges: detect_edges,
        ProcessingType.face_detection: face_detector,
    },
)



Base.metadata.create_all(bind=engine)

app = FastAPI()
app.state.limiter = limiter
app.state.image_service = image_service
app.include_router(image_router)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests. Please try again in a minute."},
        headers={"Retry-After": "60"},
    )