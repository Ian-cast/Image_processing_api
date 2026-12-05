from db_models import ProcessedImage


class ProcessedImageRepository:
    MAX_FILENAME_LENGTH = 255
    
    def __init__(self, session_factory):
        self._session_factory = session_factory

    def log(self, filename: str | None, processing_type: str) -> None:
        db = self._session_factory()

        try:
            db.add(
                ProcessedImage(
                    filename=(filename or "unknown")[:self.MAX_FILENAME_LENGTH],
                    processing_type=processing_type,
                )
            )
            db.commit()
        finally:
            db.close()