export default class ResultsComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.container = null;
        this.currentJobId = null;
        this.currentFilename = null;
    }
    
    async init() {
        this.container = document.getElementById(this.containerId);
        this.attachEvents();
    }
    
    attachEvents() {
        const newConversionBtn = document.getElementById('newConversionBtn');
        if (newConversionBtn) {
            newConversionBtn.addEventListener('click', () => this.hide());
        }
    }
    
    showResults(files, jobId, filename) {
        this.currentJobId = jobId;
        this.currentFilename = filename;
        
        const downloadLinks = document.getElementById('downloadLinks');
        
        if (downloadLinks && files) {
            let html = '';
            for (let i = 0; i < files.length; i++) {
                const file = files[i];
                html += '<button onclick="window.location.href=\'/download/' + jobId + '/' + file.format + '\'" class="btn-download">';
                html += '📥 Скачать ' + file.format.toUpperCase() + ' файл';
                html += '</button>';
            }
            downloadLinks.innerHTML = html;
        }
        
        // Сохраняем в историю
        if (window.app && window.app.components.History && filename) {
            window.app.components.History.addToHistory(filename, jobId, files);
        }
        
        this.show();
        
        if (window.app && window.app.components.ProgressTracker) {
            window.app.components.ProgressTracker.hide();
        }
    }
    
    show() {
        if (this.container) {
            this.container.style.display = 'block';
        }
    }
    
    hide() {
        if (this.container) {
            this.container.style.display = 'none';
        }
    }
}
