from flask import Blueprint, render_template, request, jsonify, send_file, current_app
import os
import uuid
import threading
import time
from werkzeug.utils import secure_filename

pdf_controller = Blueprint('pdf_controller', __name__)
jobs = {}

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

def _ocr_page_image(image, lang='deu+eng'):
    """Распознаёт текст с изображения страницы через Tesseract OCR."""
    try:
        import pytesseract
        # Windows: часто Tesseract в Program Files
        if os.name == 'nt':
            default_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            if os.path.exists(default_path):
                pytesseract.pytesseract.tesseract_cmd = default_path
        return pytesseract.image_to_string(image, lang=lang).strip()
    except Exception as e:
        err_msg = str(e).lower()
        # Tesseract не установлен
        if 'tesseract' in err_msg and 'not found' in err_msg:
            return None
        # Нет языковых данных (deu) — пробуем только eng
        if 'deu' in lang and ('language' in err_msg or 'lang' in err_msg or 'deu' in err_msg):
            try:
                return pytesseract.image_to_string(image, lang='eng').strip()
            except Exception:
                return None
        return None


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
                    try:
                        fitz_page = pdf_doc[page_num - 1]
                        mat = fitz.Matrix(2, 2)
                        pix = fitz_page.get_pixmap(matrix=mat, alpha=False)
                        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        ocr_text = _ocr_page_image(img)
                    except Exception:
                        pass
                    
                    if ocr_text:
                        text_content += ocr_text + "\n"
                        pages_with_text += 1
                    else:
                        text_content += "[OCR недоступен. Установите Tesseract: https://github.com/UB-Mannheim/tesseract/wiki. Для немецкого — языковой пакет deu.]\n"
                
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
