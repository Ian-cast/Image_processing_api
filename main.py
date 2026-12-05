
import os
from fastapi import FastAPI, UploadFile, HTTPException, Request
from fastapi.responses import StreamingResponse, JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
import io
from data_base import engine, SessionLocal
from db_models import Base
from repositories.processed_image_repository import ProcessedImageRepository


from exceptions import (
    EmptyFileError,
    FileTooLargeError,
    InvalidImageError,
    ImageTooLargeError,
    EncodingError,
)

from schemas import ProcessingType
from services.image_service import ImageService, MAX_UPLOAD_BYTES
from processors.edges import detect_edges
from processors.face_detection import FaceDetector
from processors.grayscale import grayscale
from processors.negative import negative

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

RATE_LIMIT = os.getenv("RATE_LIMIT", "10/minute")

limiter = Limiter(key_func=get_remote_address)
app = FastAPI()
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many requests. Please try again in a minute."},
        headers={"Retry-After": "60"},
    )

@app.get("/")
def read_root():
    return {"message": "Hello World"}

@app.post("/process_image")
@limiter.limit(RATE_LIMIT)
async def process_image(request: Request, file: UploadFile, processing_type: ProcessingType = ProcessingType.grayscale):
    
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        encoded_image = image_service.process(
            contents,
            processing_type,
            file.filename,
        )
    except EmptyFileError:
        raise HTTPException(
            status_code=400,
            detail="Empty file. Please upload an image.",
        )
    except FileTooLargeError:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. The maximum size is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        )
    except InvalidImageError:
        raise HTTPException(
            status_code=415,
            detail="Could not read or decode the file as an image. Please upload a valid image file.",
        )
    except ImageTooLargeError:
        raise HTTPException(
            status_code=422,
            detail="Image dimensions are too large.",
        )
    except EncodingError:
        raise HTTPException(
            status_code=500,
            detail="Could not encode the processed image.",
        )

    return StreamingResponse(
        io.BytesIO(encoded_image),
        media_type="image/jpeg",
    )