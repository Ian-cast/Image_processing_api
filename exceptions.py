class ImageError(Exception):
    """Base de todos los errores de imagen."""


class EmptyFileError(ImageError):
    """El archivo esta vacío."""


class FileTooLargeError(ImageError):
    """El archivo pasa el límite de bytes."""


class InvalidImageError(ImageError):
    """El archivo no se puede leer como imagen."""


class ImageTooLargeError(ImageError):
    """La imagen tiene demasiados píxeles."""


class EncodingError(ImageError):
    """No se pudo codificar la imagen de salida."""