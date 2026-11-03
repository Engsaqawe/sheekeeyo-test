from pathlib import Path
from hashlib import sha256
from tempfile import NamedTemporaryFile
import warnings

from flask import current_app, g, url_for
from PIL import Image, ImageOps, UnidentifiedImageError


CATEGORY_IMAGES = {
    'diini': 'diini', 'religion': 'diini', 'religious': 'diini',
    'mushkilad': 'dilema', 'dilemma': 'dilema', 'dilema': 'dilema',
    'waxbarasho': 'education', 'education': 'education',
    'qosol': 'funny', 'funny': 'funny', 'humor': 'funny', 'humour': 'funny',
    'halyeeyo': 'legendary', 'legendary': 'legendary', 'legends': 'legendary',
    'jacayl': 'love', 'jaceyl': 'love', 'love': 'love',
    'maahmaahyo': 'proverb', 'proverb': 'proverb', 'proverbs': 'proverb',
    'qisooyin': 'story', 'sheekooyin': 'story', 'story': 'story', 'stories': 'story',
    'teknoolojiyad': 'tech', 'tiknoolajiyad': 'tech', 'technology': 'tech', 'tech': 'tech',
    'xikmad': 'wisdom', 'xigmad': 'wisdom', 'wisdom': 'wisdom',
}


def _image_version(source):
    stat = source.stat()
    # ctime also detects replacements that preserve the old size and mtime.
    signature = f'webp-960-v2:{source.name}:{stat.st_mtime_ns}:{stat.st_ctime_ns}:{stat.st_size}'
    return sha256(signature.encode('ascii')).hexdigest()[:20]


def _compressed_thumbnail(source, version):
    folder = source.parent / 'optimized'
    destination = folder / f'{source.stem}-{version}.webp'
    if destination.is_file():
        return destination

    temporary = None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(source) as original:
                # Bound memory use on shared hosting; leave unsupported files intact.
                if original.width * original.height > 32000000 or original.is_animated:
                    return None
                original.thumbnail((960, 960), Image.Resampling.LANCZOS)
                image = ImageOps.exif_transpose(original)
                image = image.convert('RGBA' if 'A' in image.getbands()
                                      or 'transparency' in image.info else 'RGB')
                folder.mkdir(exist_ok=True)
                with NamedTemporaryFile(dir=folder, prefix='.thumbnail-', suffix='.tmp', delete=False) as output:
                    temporary = Path(output.name)
                    image.save(output, format='WEBP', quality=85, method=4)

        # Never publish a half-written image, or a copy of a replaced source.
        if _image_version(source) != version:
            return None
        temporary.replace(destination)
        return destination
    except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError,
            Image.DecompressionBombWarning):
        current_app.logger.warning('Unable to optimize thumbnail %s; using the original.', source.name)
        return None
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def optimized_image_url(filename):
    """Serve a reusable smaller copy of a local image, preserving the original."""
    cache = g.setdefault('_thumbnail_urls', {})
    if filename in cache:
        return cache[filename]
    root = Path(current_app.static_folder).resolve()
    source = (root / filename).resolve()
    if not source.is_relative_to(root) or not source.is_file():
        return ''
    try:
        version = _image_version(source)
        compressed = _compressed_thumbnail(source, version)
        served = compressed or source
        result = url_for('static', filename=served.relative_to(root).as_posix(), v=version)
    except OSError:
        result = url_for('static', filename=filename) if source.is_file() else ''
    cache[filename] = result
    return result


def category_image_url(category):
    names = (category.name_som, category.name_eng) if category else ()
    image = next((CATEGORY_IMAGES[name.strip().casefold()] for name in names
                  if name and name.strip().casefold() in CATEGORY_IMAGES), None)
    if image:
        filename = f'images/thumnails/sheekeeye_{image}.png'
        return optimized_image_url(filename)
    return ''
