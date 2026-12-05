import io
import os

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from exceptions import (
    EmptyFileError,
    EncodingError,
    FileTooLargeError,
    ImageTooLargeError,
    InvalidImageError,
)
from schemas import ProcessingType
from services.image_service import ImageService, MAX_UPLOAD_BYTES


RATE_LIMIT = os.getenv("RATE_LIMIT", "10/minute")

limiter = Limiter(key_func=get_remote_address)
router = APIRouter()


def get_image_service(request: Request) -> ImageService:
    return request.app.state.image_service

@router.post("/process_image")
@limiter.limit(RATE_LIMIT)
async def process_image(
    request: Request, 
    file: UploadFile, 
    processing_type: ProcessingType = ProcessingType.grayscale,
    service: ImageService = Depends(get_image_service)
    ):
    
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    try:
        encoded_image = service.process(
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