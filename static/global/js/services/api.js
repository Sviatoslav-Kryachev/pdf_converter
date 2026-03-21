// API сервис для взаимодействия с бэкендом
export class ApiService {
    constructor() {
        this.baseUrl = '';
        this.endpoints = {
            upload: '/upload',
            status: '/status',
            download: '/download',
            cleanup: '/cleanup'
        };
    }

    async uploadFile(formData) {
        try {
            const response = await fetch(this.endpoints.upload, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Ошибка загрузки');
            }

            return await response.json();
        } catch (error) {
            console.error('Upload error:', error);
            throw error;
        }
    }

    async getStatus(jobId) {
        try {
            const response = await fetch(`${this.endpoints.status}/${jobId}`);

            if (!response.ok) {
                throw new Error('Ошибка получения статуса');
            }

            return await response.json();
        } catch (error) {
            console.error('Status check error:', error);
            throw error;
        }
    }

    getDownloadUrl(jobId, format) {
        return `${this.endpoints.download}/${jobId}/${format}`;
    }

    async cleanup() {
        try {
            const response = await fetch(this.endpoints.cleanup, {
                method: 'POST'
            });
            return await response.json();
        } catch (error) {
            console.error('Cleanup error:', error);
            throw error;
        }
    }
}

export default new ApiService();