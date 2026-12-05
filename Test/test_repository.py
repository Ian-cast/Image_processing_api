from repositories.processed_image_repository import ProcessedImageRepository


class FakeSession:
    def __init__(self):
        self.added = []
        self.committed = False
        self.closed = False

    def add(self, record):
        self.added.append(record)

    def commit(self):
        self.committed = True

    def close(self):
        self.closed = True


def create_repository():
    session = FakeSession()
    repository = ProcessedImageRepository(lambda: session)
    return repository, session


def test_log_adds_record_commits_and_closes_session():
    repository, session = create_repository()

    repository.log("photo.jpg", "Grayscale")

    assert len(session.added) == 1
    assert session.added[0].filename == "photo.jpg"
    assert session.added[0].processing_type == "Grayscale"
    assert session.committed
    assert session.closed


def test_log_truncates_filename_to_column_limit():
    repository, session = create_repository()
    filename = "a" * 300

    repository.log(filename, "Negative")

    assert session.added[0].filename == filename[:255]