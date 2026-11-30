from io import BytesIO
from werkzeug.datastructures import FileStorage
from app.services import FileStorageService, UploadError

def test_upload_rejects_executable(app, tmp_path):
    app.config['UPLOAD_FOLDER'] = str(tmp_path)
    with app.app_context():
        upload = FileStorage(stream=BytesIO(b'MZ executable'), filename='malware.exe')
        try: FileStorageService().save(upload, 'cv')
        except UploadError: pass
        else: assert False, 'executable should be rejected'
