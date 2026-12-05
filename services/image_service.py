import io
import cv2
import numpy as np

from PIL import Image, UnidentifiedImageError

from exceptions import (
    EmptyFileError, FileTooLargeError, InvalidImageError,
    ImageTooLargeError, EncodingError,
)

from schemas import ProcessingType

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000


class ImageService:
    def __init__(self, repo, processors):
        self.repo = repo                # quien guarda el log
        self.processors = processors    # diccionario: tipo → procesador

    def process(self, contents: bytes, ptype: ProcessingType, filename: str | None) -> bytes:
        self._validate(contents)
        img = self._decode(contents)
        result = self.processors[ptype](img)
        encoded = self._encode(result)
        self.repo.log(filename, ptype.value)
        return encoded

    def _validate(self, contents: bytes) -> None:
        if not contents:
            raise EmptyFileError()
        if len(contents) > MAX_UPLOAD_BYTES:
            raise FileTooLargeError()

        # Read only the image header to get its dimensions, without decoding the pixels.
        try:
            with Image.open(io.BytesIO(contents)) as probe:
                width, height = probe.size
        except Image.DecompressionBombError:
            raise ImageTooLargeError()
        except (UnidentifiedImageError, OSError):
            raise InvalidImageError()

        if width * height > MAX_IMAGE_PIXELS:
            raise ImageTooLargeError()
    

    def _decode(self, contents: bytes) -> np.ndarray:
        np_array = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(np_array, cv2.IMREAD_COLOR)

        if img is None:
            raise InvalidImageError()     

        return img

    def _encode(self, result: np.ndarray) -> bytes:
        succes, encoded = cv2.imencode(".jpg", result)
        if not succes:
            raise EncodingError()
        return encoded.tobytes()