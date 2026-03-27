from flask import Blueprint, render_template, request, jsonify, send_file, current_app
import os
import uuid
import threading
import time
import shutil
import logging
from werkzeug.utils import secure_filename

pdf_controller = Blueprint('pdf_controller', __name__)
jobs = {}
logger = logging.getLogger(__name__)

@pdf_controller.route('/')
def index():
    return render_template('index.html')

@pdf_controller.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'pdf_file' not in request.files:
            return jsonify({'error': 'Файл не выбран'}), 400
        
        file = request.files['pdf_file']
        if file.filename == '':
            return jsonify({'error': 'Файл не выбран'}), 400
        
        if not file.filename.lower().endswith('.pdf'):
            return jsonify({'error': 'Только PDF файлы разрешены'}), 400
        
        output_formats = request.form.getlist('output_formats')
        header_text = request.form.get('header_text', 'Конвертированный документ')
        
        if not output_formats:
            return jsonify({'error': 'Выберите хотя бы один формат'}), 400
        
        job_id = str(uuid.uuid4())
        
        filename = secure_filename(f"{job_id}_{file.filename}")
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        jobs[job_id] = {
            'status': 'processing',
            'progress': 0,
            'message': 'Файл загружен, начинаем обработку...',
            'file_path': file_path,
            'original_filename': file.filename,
            'output_formats': output_formats,
            'header_text': header_text,
            'files': [],
            'error': None,
            'created_at': time.time()
        }
        
        app = current_app._get_current_object()
        thread = threading.Thread(target=process_pdf, args=(app, job_id))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'job_id': job_id,
            'message': 'Файл загружен, начата обработка'
        }), 202
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def _find_tesseract_cmd():
    """Возвращает путь к Tesseract из PATH или типовых каталогов Windows."""
    candidates = []

    if os.name == 'nt':
        candidates.extend([
            r'C:\Program Files\Tesseract-OCR\tesseract.exe',
            os.path.expandvars(r'%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe'),
            r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        ])

    path_cmd = shutil.which('tesseract')
    if path_cmd:
        candidates.append(path_cmd)

    for candidate in candidates:
        if candidate and os.path.exists(candidate):
            return candidate
    return None


def _get_ocr_diagnostics():
    diagnostics = {
        'tesseract_cmd': None,
        'tessdata_prefix': None,
        'available_languages': [],
        'error': None,
    }

    try:
        import pytesseract

        tesseract_cmd = _find_tesseract_cmd()
        diagnostics['tesseract_cmd'] = tesseract_cmd

        if not tesseract_cmd:
            diagnostics['error'] = 'Tesseract не найден'
            return diagnostics

        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        tessdata_dir = os.path.join(os.path.dirname(tesseract_cmd), 'tessdata')
        if os.path.isdir(tessdata_dir):
            os.environ['TESSDATA_PREFIX'] = tessdata_dir

        diagnostics['tessdata_prefix'] = os.environ.get('TESSDATA_PREFIX')
        diagnostics['available_languages'] = sorted(pytesseract.get_languages(config=''))
    except Exception as e:
        diagnostics['error'] = str(e)

    return diagnostics

def _ocr_page_image(image, lang='deu+eng'):
    """Распознаёт текст с изображения страницы через Tesseract OCR."""
    try:
        import pytesseract
        from PIL import ImageOps

        tesseract_cmd = _find_tesseract_cmd()
        if not tesseract_cmd:
            return None, 'missing_tesseract'

        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        tessdata_dir = os.path.join(os.path.dirname(tesseract_cmd), 'tessdata')
        if os.path.isdir(tessdata_dir):
            os.environ['TESSDATA_PREFIX'] = tessdata_dir

        available_languages = set(pytesseract.get_languages(config=''))
        processed_image = ImageOps.grayscale(image)
        processed_image = ImageOps.autocontrast(processed_image)
        processed_image = processed_image.point(lambda pixel: 255 if pixel > 180 else 0, mode='1')
        ocr_config = '--psm 6'

        if 'deu' in lang and 'deu' not in available_languages:
            try:
                return pytesseract.image_to_string(processed_image, lang='eng', config=ocr_config).strip(), 'fallback_eng'
            except Exception as fallback_error:
                return None, f"missing_language: {fallback_error}"

        return pytesseract.image_to_string(processed_image, lang=lang, config=ocr_config).strip(), 'ok'
    except pytesseract.TesseractError as e:
        err_msg = str(e).lower()
        logger.warning("Tesseract OCR error: %s", e)
        if any(token in err_msg for token in ['tesseract is not installed', 'not found', 'no such file']):
            return None, 'missing_tesseract'
        if 'deu' in lang and ('language' in err_msg or 'lang' in err_msg or 'deu' in err_msg):
            try:
                return pytesseract.image_to_string(processed_image, lang='eng', config=ocr_config).strip(), 'fallback_eng'
            except Exception as fallback_error:
                return None, f"missing_language: {fallback_error}"
        return None, f"ocr_error: {e}"
    except Exception as e:
        err_msg = str(e).lower()
        logger.warning("Unexpected OCR error: %s", e)
        if any(token in err_msg for token in ['tesseract is not installed', 'not found', 'no such file']):
            return None, 'missing_tesseract'
        # Нет языковых данных (deu) — пробуем только eng
        if 'deu' in lang and ('language' in err_msg or 'lang' in err_msg or 'deu' in err_msg):
            try:
                return pytesseract.image_to_string(image, lang='eng').strip(), 'fallback_eng'
            except Exception as fallback_error:
                return None, f"missing_language: {fallback_error}"
        return None, f"ocr_error: {e}"


def extract_text_simple(file_path):
    text_content = ""
    total_pages = 0
    pages_with_text = 0
    
    try:
        import pdfplumber
        import fitz  # pymupdf
        from PIL import Image
        
        with pdfplumber.open(file_path) as pdf:
            total_pages = len(pdf.pages)
            pdf_doc = fitz.open(file_path)
            
            for page_num, page in enumerate(pdf.pages, 1):
                page_text = page.extract_text()
                
                if page_text and page_text.strip():
                    text_content += f"\n--- Страница {page_num} ---\n"
                    text_content += page_text + "\n"
                    pages_with_text += 1
                else:
                    # Страница без текста — пробуем OCR
                    text_content += f"\n--- Страница {page_num} ---\n"
                    ocr_text = None
                    ocr_status = None
                    try:
                        fitz_page = pdf_doc[page_num - 1]
                        mat = fitz.Matrix(3, 3)
                        pix = fitz_page.get_pixmap(matrix=mat, alpha=False)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        ocr_text, ocr_status = _ocr_page_image(img)
                    except Exception as e:
                        ocr_status = f"page_render_error: {e}"
                    
                    if ocr_text and ocr_text.strip():
                        text_content += ocr_text + "\n"
                        pages_with_text += 1
                    else:
                        if ocr_status == 'missing_language':
                            text_content += "[OCR найден, но отсутствует языковой пакет 'deu'. Установите German language data для Tesseract или переключите OCR на английский.]\n"
                        elif ocr_status == 'missing_tesseract':
                            text_content += "[OCR недоступен. Tesseract не найден в PATH и типовых папках установки. Добавьте tesseract.exe в PATH или укажите путь вручную. Для немецкого языка нужен пакет deu.]\n"
                        elif ocr_status == 'fallback_eng':
                            text_content += "[OCR переключился на английский, но на странице не найден распознаваемый текст. Если документ на немецком, установите пакет deu для новой версии Tesseract.]\n"
                        elif ocr_status == 'ok':
                            text_content += "[OCR отработал без ошибки, но не смог извлечь текст с этой страницы. Проверьте качество скана или язык распознавания.]\n"
                        elif ocr_status and ocr_status.startswith('missing_language:'):
                            text_content += f"[OCR: отсутствует языковой пакет 'deu' или не сработал fallback на 'eng'. Детали: {ocr_status}]\n"
                        elif ocr_status and ocr_status.startswith('page_render_error:'):
                            text_content += f"[Ошибка подготовки страницы для OCR: {ocr_status}]\n"
                        elif ocr_status and ocr_status.startswith('ocr_error:'):
                            text_content += f"[OCR ошибка Tesseract: {ocr_status}]\n"
                        else:
                            text_content += "[OCR не смог распознать страницу. Проверьте установку Tesseract и наличие языкового пакета deu.]\n"
                
                progress = 10 + int((page_num / total_pages) * 80)
                current_job = get_current_job_from_path(file_path)
                if current_job:
                    current_job['progress'] = progress
                    current_job['current_page'] = page_num
                    current_job['message'] = f'Обработка страницы {page_num}/{total_pages}...'
                
                time.sleep(0.05)
            
            pdf_doc.close()
                
    except Exception as e:
        text_content = f"Ошибка: {str(e)}\n"
    
    return text_content, total_pages, pages_with_text

def get_current_job_from_path(file_path):
    for job_id, job in jobs.items():
        if job.get('file_path') == file_path:
            return job
    return None

def process_pdf(app, job_id):
    with app.app_context():
        try:
            job = jobs.get(job_id)
            if not job:
                return
            
            file_path = job['file_path']
            output_formats = job['output_formats']
            header_text = job['header_text']
            
            job['progress'] = 10
            job['message'] = 'Извлекаем текст из PDF...'
            job['ocr_diagnostics'] = _get_ocr_diagnostics()
            
            text_content, total_pages, pages_with_text = extract_text_simple(file_path)
            
            output_files = []
            
            if 'docx' in output_formats:
                job['progress'] = 70
                job['message'] = 'Создаем DOCX файл...'
                
                try:
                    from docx import Document
                    from docx.enum.text import WD_ALIGN_PARAGRAPH
                    
                    doc = Document()
                    title = doc.add_heading(header_text, 0)
                    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    
                    doc.add_paragraph(f"Исходный файл: {job['original_filename']}")
                    doc.add_paragraph(f"Всего страниц: {total_pages}")
                    doc.add_paragraph(f"Страниц с текстом: {pages_with_text}")
                    doc.add_paragraph(f"Дата: {time.strftime('%d.%m.%Y %H:%M:%S')}")
                    doc.add_paragraph()
                    doc.add_paragraph("=" * 50)
                    doc.add_paragraph()
                    
                    for line in text_content.split('\n'):
                        if line.strip():
                            doc.add_paragraph(line)
                    
                    docx_path = os.path.join(current_app.config['OUTPUT_FOLDER'], f"{job_id}_converted.docx")
                    doc.save(docx_path)
                    
                    output_files.append({
                        'format': 'docx',
                        'path': docx_path,
                        'name': job['original_filename'].replace('.pdf', '_converted.docx')
                    })
                except Exception as e:
                    print(f"DOCX error: {e}")
            
            if 'txt' in output_formats:
                job['progress'] = 85
                job['message'] = 'Создаем TXT файл...'
                
                try:
                    txt_path = os.path.join(current_app.config['OUTPUT_FOLDER'], f"{job_id}_converted.txt")
                    with open(txt_path, 'w', encoding='utf-8') as f:
                        f.write(f"{header_text}\n")
                        f.write("=" * 50 + "\n")
                        f.write(f"Исходный файл: {job['original_filename']}\n")
                        f.write(f"Всего страниц: {total_pages}\n")
                        f.write(f"Страниц с текстом: {pages_with_text}\n")
                        f.write(f"Дата: {time.strftime('%d.%m.%Y %H:%M:%S')}\n")
                        f.write("=" * 50 + "\n\n")
                        f.write(text_content)
                    
                    output_files.append({
                        'format': 'txt',
                        'path': txt_path,
                        'name': job['original_filename'].replace('.pdf', '_converted.txt')
                    })
                except Exception as e:
                    print(f"TXT error: {e}")
            
            job['status'] = 'completed'
            job['progress'] = 100
            job['message'] = f'Конвертация завершена! Обработано {total_pages} страниц, текст найден на {pages_with_text} страницах.'
            job['files'] = output_files
            
        except Exception as e:
            if job_id in jobs:
                jobs[job_id]['status'] = 'error'
                jobs[job_id]['error'] = str(e)
                jobs[job_id]['message'] = f'Ошибка: {str(e)}'

@pdf_controller.route('/status/<job_id>')
def get_status(job_id):
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Задание не найдено'}), 404
    
    response = {
        'status': job['status'],
        'progress': job['progress'],
        'message': job['message']
    }
    
    if 'total_pages' in job:
        response['total_pages'] = job.get('total_pages', 0)
    if 'current_page' in job:
        response['current_page'] = job.get('current_page', 0)
    if 'ocr_diagnostics' in job:
        response['ocr_diagnostics'] = job.get('ocr_diagnostics', {})
    
    if job['status'] == 'completed':
        response['files'] = job.get('files', [])
    if job['status'] == 'error':
        response['error'] = job.get('error', '')
    
    return jsonify(response)

@pdf_controller.route('/download/<job_id>/<format_type>')
def download_file(job_id, format_type):
    job = jobs.get(job_id)
    if not job or job['status'] != 'completed':
        return jsonify({'error': 'Файл не найден'}), 404
    
    for file_info in job.get('files', []):
        if file_info['format'] == format_type:
            if os.path.exists(file_info['path']):
                return send_file(
                    file_info['path'],
                    as_attachment=True,
                    download_name=file_info['name']
                )
    return jsonify({'error': 'Файл не найден'}), 404
