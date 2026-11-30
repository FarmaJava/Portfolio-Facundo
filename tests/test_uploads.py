from io import BytesIO
from pathlib import Path
from werkzeug.datastructures import FileStorage
from pypdf import PdfWriter
from PIL import Image
from app.services import FileStorageService, UploadError


def upload(data, filename):
    return FileStorage(stream=BytesIO(data), filename=filename)

def make_png(color='blue'):
    stream=BytesIO(); Image.new('RGB',(3,3),color=color).save(stream,format='PNG'); return stream.getvalue()

def make_pdf():
    writer=PdfWriter(); writer.add_blank_page(width=72,height=72); stream=BytesIO(); writer.write(stream); return stream.getvalue()

def test_valid_image_and_pdf_are_saved_with_random_names(app,tmp_path):
    app.config['UPLOAD_FOLDER']=str(tmp_path)
    with app.app_context():
        service=FileStorageService()
        image=service.save(upload(make_png(),'photo.png'),'profile')
        pdf=service.save(upload(make_pdf(),'resume.pdf'),'cv')
        assert image.startswith('profile/') and image!='profile/photo.png'
        assert pdf.startswith('cv/') and pdf!='cv/resume.pdf'
        assert (tmp_path/image).is_file() and (tmp_path/pdf).is_file()
        service.delete(image); assert not (tmp_path/image).exists()

def test_executable_renamed_as_pdf_is_rejected(app,tmp_path):
    app.config['UPLOAD_FOLDER']=str(tmp_path)
    with app.app_context():
        try: FileStorageService().save(upload(b'MZ executable bytes','malware.pdf'),'cv')
        except UploadError: pass
        else: assert False, 'executable renamed as PDF must be rejected'

def test_corrupt_image_and_extension_mismatch_are_rejected(app,tmp_path):
    app.config['UPLOAD_FOLDER']=str(tmp_path)
    with app.app_context():
        service=FileStorageService()
        for file in [upload(b'not an image','broken.png'), upload(make_png(),'photo.jpg')]:
            try: service.save(file,'profile')
            except UploadError: pass
            else: assert False, 'invalid or mismatched image should be rejected'

def test_oversized_upload_is_rejected_before_decode(app,tmp_path):
    app.config['UPLOAD_FOLDER']=str(tmp_path)
    payload=b'x'*(5*1024*1024+1)
    with app.app_context():
        try: FileStorageService().save(upload(payload,'large.png'),'profile')
        except UploadError as exc: assert 'supera el tamaño' in str(exc)
        else: assert False, 'oversized upload should be rejected'

def test_large_image_is_resized_and_reencoded(app,tmp_path):
    app.config['UPLOAD_FOLDER']=str(tmp_path)
    source=BytesIO(); Image.new('RGB',(3200,2200),color='navy').save(source,format='PNG')
    with app.app_context():
        relative=FileStorageService().save(upload(source.getvalue(),'large.png'),'project')
        with Image.open(tmp_path/relative) as saved:
            assert saved.width <= 1920 and saved.height <= 1200
            assert saved.format == 'PNG'
