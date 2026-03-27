export default class UploadFormComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.form = null;
        this.fileInput = null;
        this.submitBtn = null;
        this.fileNameDisplay = null;
    }
    
    async init() {
        console.log('UploadForm инициализирован');
        this.form = document.getElementById('uploadForm');
        this.fileInput = document.getElementById('pdfFile');
        this.submitBtn = document.getElementById('submitBtn');
        this.fileNameDisplay = document.getElementById('fileNameDisplay');
        
        if (this.form) {
            this.attachEvents();
            console.log('События формы привязаны');
        } else {
            console.error('Форма не найдена!');
        }
    }
    
    attachEvents() {
        const self = this;
        this.form.addEventListener('submit', function(e) {
            self.handleSubmit(e);
        });
        
        if (this.fileInput) {
            this.fileInput.addEventListener('change', function(e) {
                self.handleFileSelect(e);
            });
        }
    }
    
    handleFileSelect(event) {
        const file = event.target.files[0];
        if (file && this.fileNameDisplay) {
            this.fileNameDisplay.textContent = file.name;
            console.log('Выбран файл:', file.name);
            
            if (window.app && window.app.components.ProgressTracker) {
                const currentFileSpan = document.getElementById('currentFile');
                if (currentFileSpan) {
                    currentFileSpan.textContent = file.name;
                }
                const fileSizeSpan = document.getElementById('fileSize');
                if (fileSizeSpan) {
                    const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
                    fileSizeSpan.textContent = sizeMB + ' MB';
                }
            }
        }
    }

    resetFormState() {
        if (this.form) {
            this.form.reset();
        }

        if (this.fileInput) {
            this.fileInput.value = '';
        }

        if (this.fileNameDisplay) {
            this.fileNameDisplay.textContent = 'Файл не выбран';
        }
    }
    
    async handleSubmit(event) {
        event.preventDefault();
        console.log('Форма отправлена');
        
        const formData = new FormData(this.form);
        const file = this.fileInput.files[0];
        
        if (!file) {
            alert('Пожалуйста, выберите PDF файл');
            return;
        }
        
        if (this.submitBtn) {
            this.submitBtn.classList.add('loading');
            this.submitBtn.disabled = true;
        }
        
        try {
            console.log('Отправка файла:', file.name);
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            console.log('Ответ сервера:', data);
            
            if (data.error) {
                throw new Error(data.error);
            }
            
            const tracker = document.getElementById('progressTracker');
            if (tracker) {
                tracker.style.display = 'block';
                console.log('ProgressTracker показан');
            }
            
            if (window.app && window.app.components.ProgressTracker) {
                console.log('Запуск отслеживания для job_id:', data.job_id);
                // Передаем имя файла в startTracking
                window.app.components.ProgressTracker.startTracking(data.job_id, file.name);
            } else {
                console.error('ProgressTracker не найден');
            }

            this.resetFormState();
            
        } catch (error) {
            console.error('Upload error:', error);
            alert('Ошибка загрузки: ' + error.message);
        } finally {
            if (this.submitBtn) {
                this.submitBtn.classList.remove('loading');
                this.submitBtn.disabled = false;
            }
        }
    }
}
