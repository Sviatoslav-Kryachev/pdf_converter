export default class HeaderComponent {
    constructor(containerId) {
        this.containerId = containerId;
        this.element = null;
    }
    
    async init() {
        this.element = document.getElementById(this.containerId);
        this.attachEvents();
        this.updateStats();
    }
    
    attachEvents() {
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', () => this.toggleTheme());
        }
    }
    
    updateStats() {
        const history = JSON.parse(localStorage.getItem('conversionHistory') || '[]');
        const totalSpan = document.getElementById('total-conversions');
        if (totalSpan) {
            totalSpan.textContent = history.length;
        }
    }
    
    toggleTheme() {
        document.body.classList.toggle('dark-theme');
        const isDark = document.body.classList.contains('dark-theme');
        localStorage.setItem('theme', isDark ? 'dark' : 'light');
        
        const toggleBtn = document.getElementById('theme-toggle');
        if (toggleBtn) {
            toggleBtn.textContent = isDark ? '☀️' : '🌙';
        }
    }
}
