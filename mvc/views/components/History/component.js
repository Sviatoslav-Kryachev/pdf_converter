export default class HistoryComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.container = null;
    }
    
    async init() {
        this.container = document.getElementById(this.containerId);
        this.loadHistory();
        this.attachEvents();
    }
    
    attachEvents() {
        const clearBtn = document.getElementById('clearHistoryBtn');
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearHistory());
        }
        
        const refreshBtn = document.getElementById('refreshHistoryBtn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => this.loadHistory());
        }
        
        const exportBtn = document.getElementById('exportHistoryBtn');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportHistory());
        }
    }
    
    loadHistory() {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        const historyList = document.getElementById('historyList');
        const historyCount = document.getElementById('historyCount');
        
        if (historyCount) {
            historyCount.textContent = history.length + ' записей';
        }
        
        if (!historyList) return;
        
        if (history.length === 0) {
            historyList.innerHTML = '<div class="empty-state"><div class="empty-icon">📭</div><p>История пуста</p><small>Сконвертируйте первый PDF файл</small></div>';
            return;
        }
        
        let html = '';
        // Показываем последние 10 записей
        const recentHistory = history.slice(-10).reverse();
        
        for (let i = 0; i < recentHistory.length; i++) {
            const item = recentHistory[i];
            html += '<div class="history-item">';
            html += '<div class="history-info">';
            html += '<strong>' + this.escapeHtml(item.filename) + '</strong>';
            html += '<div class="history-date">' + new Date(item.date).toLocaleString() + '</div>';
            html += '</div>';
            html += '<div class="history-actions">';
            for (const file of item.files) {
                html += '<button onclick="window.location.href=\'/download/' + item.jobId + '/' + file.format + '\'" class="btn-small">' + file.format.toUpperCase() + '</button>';
            }
            html += '</div>';
            html += '</div>';
        }
        historyList.innerHTML = html;
    }
    
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    addToHistory(filename, jobId, files) {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        
        // Добавляем новую запись
        history.push({
            filename: filename,
            jobId: jobId,
            files: files,
            date: new Date().toISOString()
        });
        
        // Оставляем только последние 50 записей
        while (history.length > 50) history.shift();
        
        localStorage.setItem('conversionHistory', JSON.stringify(history));
        this.loadHistory();
        
        console.log('✅ Добавлено в историю:', filename);
    }
    
    clearHistory() {
        if (confirm('Вы уверены, что хотите очистить историю?')) {
            localStorage.removeItem('conversionHistory');
            this.loadHistory();
            console.log('История очищена');
        }
    }
    
    exportHistory() {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        const dataStr = JSON.stringify(history, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
        
        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', 'pdf_converter_history_' + new Date().toISOString().slice(0,19) + '.json');
        linkElement.click();
        
        console.log('История экспортирована');
    }
}
