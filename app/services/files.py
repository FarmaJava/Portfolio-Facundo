"""Validated storage for portfolio files, outside executable/static web paths."""
from io import BytesIO
from pathlib import Path
from uuid import uuid4
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image, ImageOps
from pypdf import PdfReader

IMAGE_EXTENSIONS = {'png': 'PNG', 'jpg': 'JPEG', 'jpeg': 'JPEG', 'webp': 'WEBP'}
ALLOWED = {'profile': set(IMAGE_EXTENSIONS), 'project': set(IMAGE_EXTENSIONS),
           'education': set(IMAGE_EXTENSIONS), 'cv': {'pdf'}}
MAX_BYTES = {'profile': 5 * 1024 * 1024, 'project': 5 * 1024 * 1024,
             'education': 2 * 1024 * 1024, 'cv': 8 * 1024 * 1024}
MAX_DIMENSIONS = {'profile': (2400, 1600), 'project': (1920, 1200), 'education': (1200, 1200)}

class UploadError(ValueError):
    pass

class FileStorageService:
    """Validate real file structure, then store with a random name."""
    def save(self, file_storage, purpose):
        if purpose not in ALLOWED: raise UploadError('Tipo de archivo no permitido.')
        if not file_storage or not file_storage.filename: raise UploadError('Seleccioná un archivo.')
        original = secure_filename(file_storage.filename)
        if '.' not in original: raise UploadError('El archivo debe tener extensión válida.')
        extension = original.rsplit('.', 1)[1].lower()
        if extension not in ALLOWED[purpose]: raise UploadError('Extensión no permitida.')
        data = file_storage.read(MAX_BYTES[purpose] + 1)
        file_storage.seek(0)
        if not data or len(data) > MAX_BYTES[purpose]:
            raise UploadError('El archivo está vacío o supera el tamaño permitido.')
        if purpose == 'cv':
            try:
                if not data.startswith(b'%PDF-'): raise ValueError('Invalid PDF header')
                reader = PdfReader(BytesIO(data), strict=True)
                if reader.is_encrypted or len(reader.pages) < 1: raise ValueError('No readable pages')
                _ = reader.pages[0].mediabox
            except Exception as exc:
                raise UploadError('El archivo no es un PDF válido o está dañado.') from exc
        else:
            try:
                image = Image.open(BytesIO(data))
                actual_format = image.format
                if image.width > 12000 or image.height > 12000 or image.width * image.height > 40000000:
                    raise UploadError('La imagen supera las dimensiones máximas permitidas.')
                image.verify()
                if actual_format != IMAGE_EXTENSIONS[extension]:
                    raise UploadError('La extensión no coincide con el formato real de la imagen.')
                image = ImageOps.exif_transpose(Image.open(BytesIO(data)))
                image.thumbnail(MAX_DIMENSIONS[purpose], Image.Resampling.LANCZOS)
                has_alpha = 'A' in image.getbands() or 'transparency' in image.info
                if actual_format == 'JPEG':
                    if has_alpha:
                        rgba = image.convert('RGBA')
                        background = Image.new('RGB', rgba.size, 'white')
                        background.paste(rgba, mask=rgba.getchannel('A'))
                        image = background
                    else:
                        image = image.convert('RGB')
                elif actual_format in {'PNG', 'WEBP'}:
                    image = image.convert('RGBA' if has_alpha else 'RGB')
                optimized = BytesIO()
                if actual_format == 'JPEG':
                    image.save(optimized, format='JPEG', quality=84, optimize=True, progressive=True)
                elif actual_format == 'WEBP':
                    image.save(optimized, format='WEBP', quality=82, method=4)
                else:
                    image.save(optimized, format='PNG', optimize=True)
                data = optimized.getvalue()
                if not data or len(data) > MAX_BYTES[purpose]:
                    raise UploadError('La imagen optimizada supera el tamaño permitido.')
            except UploadError:
                raise
            except Exception as exc:
                raise UploadError('La imagen no es válida.') from exc
        folder = Path(current_app.config['UPLOAD_FOLDER']) / purpose
        folder.mkdir(parents=True, exist_ok=True)
        filename = f'{uuid4().hex}.{extension}'
        (folder / filename).write_bytes(data)
        return f'{purpose}/{filename}'

    def delete(self, relative_path):
        if not relative_path: return
        root = Path(current_app.config['UPLOAD_FOLDER']).resolve()
        target = (root / relative_path).resolve()
        if root not in target.parents: raise UploadError('Ruta de archivo inválida.')
        target.unlink(missing_ok=True)
