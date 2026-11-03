from io import BytesIO
from pathlib import Path
from uuid import uuid4
import warnings

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError


def save_author_image(upload):
    if not upload or not upload.filename:
        return None
    limit = current_app.config.get('MAX_CONTENT_LENGTH') or 16 * 1024 * 1024
    data = upload.stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Dooro sawir ka yar 16 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as source:
                if source.format not in ('JPEG', 'PNG', 'WEBP'):
                    raise ValueError("Dooro sawir noociisu yahay JPG, PNG ama WebP.")
                if source.width * source.height > 64000000:
                    raise ValueError("Dooro sawir cabbirkiisu ka yar yahay kan.")
                image = ImageOps.exif_transpose(source).convert('RGB')
                image = ImageOps.fit(image, (256, 256))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as error:
        raise ValueError("Dooro sawir sax ah oo noociisu yahay JPG, PNG ama WebP.") from error
    filename = 'author-' + uuid4().hex + '.jpg'
    folder = Path(current_app.root_path) / 'static' / 'uploads'
    folder.mkdir(parents=True, exist_ok=True)
    image.save(folder / filename, format='JPEG', quality=88)
    return filename
