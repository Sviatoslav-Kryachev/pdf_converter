export default class ProgressTrackerComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.container = null;
        this.statusInterval = null;
        this.currentJobId = null;
        this.currentFilename = null;
        this.startTime = null;
    }
    
    async init() {
        this.container = document.getElementById(this.containerId);
    }
    
    startTracking(jobId, filename) {
        this.currentJobId = jobId;
        this.currentFilename = filename;
        this.startTime = Date.now();
        this.show();
        
        if (this.statusInterval) {
            clearInterval(this.statusInterval);
        }
        
        this.statusInterval = setInterval(() => this.checkStatus(), 1000);
    }
    
    async checkStatus() {
        if (!this.currentJobId) return;
        
        try {
            const response = await fetch('/status/' + this.currentJobId);
            const data = await response.json();
            
            this.updateProgress(data);
            
            if (data.status === 'completed') {
                this.stopTracking();
                if (window.app && window.app.components.Results) {
                    window.app.components.Results.showResults(data.files, this.currentJobId, this.currentFilename);
                }
            } else if (data.status === 'error') {
                this.stopTracking();
                this.showError(data.error);
            }
            
        } catch (error) {
            console.error('Status check error:', error);
        }
    }
    
    updateProgress(data) {
        const progressBar = document.getElementById('progressBar');
        const statusMessage = document.getElementById('statusMessage');
        const pageInfo = document.getElementById('pageInfo');
        
        if (progressBar) {
            progressBar.style.width = data.progress + '%';
            const progressText = progressBar.querySelector('.progress-text');
            if (progressText) progressText.textContent = data.progress + '%';
        }
        
        if (statusMessage) {
            const statusText = statusMessage.querySelector('.status-text');
            if (statusText) statusText.textContent = data.message;
        }
        
        if (pageInfo && data.total_pages) {
            if (data.current_page) {
                pageInfo.textContent = data.current_page + ' / ' + data.total_pages;
            } else {
                pageInfo.textContent = data.total_pages + ' страниц';
            }
        }
        
        const processingTimeSpan = document.getElementById('processingTime');
        if (processingTimeSpan && this.startTime) {
            const elapsed = Math.floor((Date.now() - this.startTime) / 1000);
            processingTimeSpan.textContent = elapsed + ' сек';
        }

        this.updateOcrDiagnostics(data.ocr_diagnostics);
        
        this.updateSteps(data.progress);
    }

    updateOcrDiagnostics(diagnostics) {
        const diagnosticsBox = document.getElementById('ocrDiagnostics');
        if (!diagnosticsBox || !diagnostics) {
            return;
        }

        diagnosticsBox.style.display = 'block';

        const tesseractCmd = document.getElementById('ocrTesseractCmd');
        const tessdataPrefix = document.getElementById('ocrTessdataPrefix');
        const languages = document.getElementById('ocrLanguages');
        const errorRow = document.getElementById('ocrDiagnosticsErrorRow');
        const errorValue = document.getElementById('ocrDiagnosticsError');

        if (tesseractCmd) {
            tesseractCmd.textContent = diagnostics.tesseract_cmd || '-';
        }

        if (tessdataPrefix) {
            tessdataPrefix.textContent = diagnostics.tessdata_prefix || '-';
        }

        if (languages) {
            const list = diagnostics.available_languages || [];
            languages.textContent = list.length ? list.join(', ') : '-';
        }

        if (errorRow && errorValue) {
            if (diagnostics.error) {
                errorRow.style.display = 'flex';
                errorValue.textContent = diagnostics.error;
            } else {
                errorRow.style.display = 'none';
                errorValue.textContent = '-';
            }
        }
    }
    
    updateSteps(progress) {
        const steps = document.querySelectorAll('.step');
        
        steps.forEach((step, index) => {
            step.classList.remove('active', 'completed');
            if (progress >= (index + 1) * 25) {
                step.classList.add('completed');
            } else if (progress >= index * 25) {
                step.classList.add('active');
            }
        });
    }
    
    show() {
        if (this.container) {
            this.container.style.display = 'block';
            this.container.style.animation = 'fadeIn 0.3s ease';
        }
    }
    
    hide() {
        if (this.container) {
            this.container.style.animation = 'fadeOut 0.3s ease';
            setTimeout(() => {
                this.container.style.display = 'none';
            }, 300);
        }
    }
    
    stopTracking() {
        if (this.statusInterval) {
            clearInterval(this.statusInterval);
            this.statusInterval = null;
        }
    }
    
    showError(message) {
        const statusMessage = document.getElementById('statusMessage');
        if (statusMessage) {
            const statusText = statusMessage.querySelector('.status-text');
            if (statusText) {
                statusText.innerHTML = '<span style="color: red;">❌ ' + message + '</span>';
            }
        }
    }
}
