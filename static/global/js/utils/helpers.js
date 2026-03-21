// Вспомогательные функции
export class Helpers {
    static formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    static formatDate(date) {
        return new Date(date).toLocaleString('ru-RU');
    }

    static getFileExtension(filename) {
        return filename.split('.').pop().toLowerCase();
    }

    static debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    static generateId() {
        return Date.now().toString(36) + Math.random().toString(36).substr(2);
    }

    static showNotification(message, type = 'info') {
        // Можно реализовать систему уведомлений
        console.log(`[${type.toUpperCase()}] ${message}`);
    }
}

export default Helpers;