"""Safe, randomized upload storage for portfolio image and CV assets."""
from pathlib import Path
from uuid import uuid4
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image

ALLOWED = {'profile': {'png', 'jpg', 'jpeg', 'webp'}, 'project': {'png', 'jpg', 'jpeg', 'webp'}, 'education': {'png', 'jpg', 'jpeg', 'webp'}, 'cv': {'pdf'}}
MAX_BYTES = {'profile': 5 * 1024 * 1024, 'project': 5 * 1024 * 1024, 'education': 2 * 1024 * 1024, 'cv': 8 * 1024 * 1024}
class UploadError(ValueError): pass
class FileStorageService:
    """Abstraction boundary for upload validation and persistence."""
    def save(self, file_storage, purpose):
        if purpose not in ALLOWED: raise UploadError('Tipo de archivo no permitido.')
        if not file_storage or not file_storage.filename: raise UploadError('Seleccioná un archivo.')
        original = secure_filename(file_storage.filename)
        if '.' not in original: raise UploadError('El archivo debe tener extensión válida.')
        ext = original.rsplit('.', 1)[1].lower()
        if ext not in ALLOWED[purpose]: raise UploadError('Extensión no permitida.')
        data = file_storage.read(MAX_BYTES[purpose] + 1)
        file_storage.seek(0)
        if not data or len(data) > MAX_BYTES[purpose]: raise UploadError('El archivo está vacío o supera el tamaño permitido.')
        if purpose == 'cv':
            if not data.startswith(b'%PDF-'): raise UploadError('El archivo no parece ser un PDF válido.')
        else:
            try:
                import io
                with Image.open(io.BytesIO(data)) as image:
                    image.verify()
            except Exception as exc: raise UploadError('La imagen no es válida.') from exc
        folder = Path(current_app.config['UPLOAD_FOLDER']) / purpose
        folder.mkdir(parents=True, exist_ok=True)
        filename = f'{uuid4().hex}.{ext}'
        destination = folder / filename
        destination.write_bytes(data)
        return f'{purpose}/{filename}'
    def delete(self, relative_path):
        if not relative_path: return
        root = Path(current_app.config['UPLOAD_FOLDER']).resolve()
        target = (root / relative_path).resolve()
        if root not in target.parents: raise UploadError('Ruta de archivo inválida.')
        target.unlink(missing_ok=True)
