export default class HistoryComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.container = null;
        this.historyExpanded = false;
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

        const historyList = document.getElementById('historyList');
        if (historyList) {
            historyList.addEventListener('click', (event) => {
                const toggleBtn = event.target.closest('#historyToggleBtn');
                if (toggleBtn) {
                    this.historyExpanded = !this.historyExpanded;
                    this.loadHistory();
                    return;
                }

                const deleteBtn = event.target.closest('.history-delete-btn');
                if (deleteBtn) {
                    this.deleteHistoryItem(
                        deleteBtn.dataset.jobId,
                        deleteBtn.dataset.date,
                        deleteBtn.dataset.filename
                    );
                }
            });
        }
    }

    loadHistory() {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        const historyList = document.getElementById('historyList');
        const historyCount = document.getElementById('historyCount');

        if (historyCount) {
            historyCount.textContent = history.length + ' записей';
        }

        if (!historyList) {
            return;
        }

        if (history.length === 0) {
            historyList.innerHTML = '<div class="empty-state"><div class="empty-icon">📭</div><p>История пуста</p><small>Сконвертируйте первый PDF файл</small></div>';
            return;
        }

        const recentHistory = history.slice(-10).reverse();
        const visibleItems = recentHistory.slice(0, 3);
        const hiddenItems = recentHistory.slice(3);

        let html = visibleItems.map((item) => this.renderHistoryItem(item)).join('');

        if (hiddenItems.length > 0) {
            html += '<div class="history-accordion">';
            html += '<button id="historyToggleBtn" class="history-toggle-btn" type="button" aria-expanded="' + (this.historyExpanded ? 'true' : 'false') + '">';
            html += this.historyExpanded
                ? 'Скрыть старые записи'
                : 'Показать ещё ' + hiddenItems.length + ' запис' + this.getRecordsWord(hiddenItems.length);
            html += '</button>';

            if (this.historyExpanded) {
                html += '<div class="history-accordion-content">';
                html += hiddenItems.map((item) => this.renderHistoryItem(item)).join('');
                html += '</div>';
            }

            html += '</div>';
        }

        historyList.innerHTML = html;
    }

    renderHistoryItem(item) {
        let html = '<div class="history-item">';
        html += '<div class="history-info">';
        html += '<strong>' + this.escapeHtml(item.filename) + '</strong>';
        html += '<div class="history-date">' + new Date(item.date).toLocaleString() + '</div>';
        html += '</div>';
        html += '<div class="history-actions">';

        for (const file of item.files) {
            html += '<button onclick="window.location.href=\'/download/' + item.jobId + '/' + file.format + '\'" class="btn-small">' + file.format.toUpperCase() + '</button>';
        }

        html += '<button class="btn-small btn-delete history-delete-btn" type="button" data-job-id="' + this.escapeHtml(item.jobId) + '" data-date="' + this.escapeHtml(item.date) + '" data-filename="' + this.escapeHtml(item.filename) + '">Удалить</button>';
        html += '</div>';
        html += '</div>';
        return html;
    }

    getRecordsWord(count) {
        if (count % 10 === 1 && count % 100 !== 11) {
            return 'ь';
        }

        if ([2, 3, 4].includes(count % 10) && ![12, 13, 14].includes(count % 100)) {
            return 'и';
        }

        return 'ей';
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    addToHistory(filename, jobId, files) {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');

        history.push({
            filename: filename,
            jobId: jobId,
            files: files,
            date: new Date().toISOString()
        });

        while (history.length > 50) {
            history.shift();
        }

        localStorage.setItem('conversionHistory', JSON.stringify(history));
        this.loadHistory();

        console.log('✅ Добавлено в историю:', filename);
    }

    deleteHistoryItem(jobId, date, filename) {
        const displayName = filename || 'Файл';
        if (!window.confirm('Вы уверены, что хотите удалить этот файл из истории?\n\n' + displayName)) {
            return;
        }

        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        const nextHistory = history.filter((item) => !(item.jobId === jobId && item.date === date));

        localStorage.setItem('conversionHistory', JSON.stringify(nextHistory));
        this.loadHistory();
        this.showNotification('Файл "' + displayName + '" удалён из истории');
    }

    showNotification(message) {
        if (!this.container) {
            return;
        }

        const existingNotification = this.container.querySelector('.history-notification');
        if (existingNotification) {
            existingNotification.remove();
        }

        const notification = document.createElement('div');
        notification.className = 'history-notification';
        notification.textContent = message;
        this.container.prepend(notification);

        window.setTimeout(() => {
            notification.classList.add('is-visible');
        }, 10);

        window.setTimeout(() => {
            notification.classList.remove('is-visible');
            window.setTimeout(() => notification.remove(), 250);
        }, 2200);
    }

    clearHistory() {
        if (confirm('Вы уверены, что хотите очистить историю?')) {
            localStorage.removeItem('conversionHistory');
            this.historyExpanded = false;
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
        linkElement.setAttribute('download', 'pdf_converter_history_' + new Date().toISOString().slice(0, 19) + '.json');
        linkElement.click();

        console.log('История экспортирована');
    }
}
