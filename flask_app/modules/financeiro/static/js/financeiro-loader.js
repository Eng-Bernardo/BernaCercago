/**
 * Financeiro Module - Loading & Skeleton Utilities
 * Sistema de carregamento padronizado com skeleton screens
 */

const FinanceiroLoader = {
    /**
     * Mostra skeleton loading para KPI cards
     */
    showKPISkeletons: function(containerId, count = 4) {
        const container = document.getElementById(containerId);
        if (!container) return;
        
        container.innerHTML = '';
        for (let i = 0; i < count; i++) {
            const skeletonCard = `
                <div class="kpi-card">
                    <div class="skeleton skeleton-text" style="width: 60%; height: 14px;"></div>
                    <div class="skeleton skeleton-text-lg" style="width: 80%; height: 32px; margin-top: 12px;"></div>
                    <div class="skeleton skeleton-text" style="width: 40%; height: 12px; margin-top: 8px;"></div>
                </div>
            `;
            container.innerHTML += skeletonCard;
        }
    },

    /**
     * Mostra skeleton loading para tabelas
     */
    showTableSkeleton: function(tableId, rows = 5) {
        const table = document.getElementById(tableId);
        if (!table) return;
        
        const tbody = table.querySelector('tbody');
        if (!tbody) return;
        
        tbody.innerHTML = '';
        for (let i = 0; i < rows; i++) {
            const tr = document.createElement('tr');
            const cols = table.querySelectorAll('thead th').length;
            
            for (let j = 0; j < cols; j++) {
                const td = document.createElement('td');
                td.innerHTML = '<div class="skeleton skeleton-text"></div>';
                tr.appendChild(td);
            }
            tbody.appendChild(tr);
        }
    },

    /**
     * Mostra skeleton loading para gráficos
     */
    showChartSkeleton: function(canvasId) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        const container = canvas.parentElement;
        const skeleton = document.createElement('div');
        skeleton.className = 'skeleton skeleton-chart';
        skeleton.id = canvasId + '-skeleton';
        
        canvas.style.display = 'none';
        container.appendChild(skeleton);
    },

    /**
     * Remove skeleton e mostra o conteúdo real
     */
    hideChartSkeleton: function(canvasId) {
        const canvas = document.getElementById(canvasId);
        const skeleton = document.getElementById(canvasId + '-skeleton');
        
        if (canvas) canvas.style.display = 'block';
        if (skeleton) skeleton.remove();
    },

    /**
     * Simula carregamento com skeleton (para dados estáticos)
     */
    simulateLoading: function(callback, duration = 800) {
        setTimeout(callback, duration);
    },

    /**
     * Mostra spinner de loading genérico
     */
    showSpinner: function(containerId, message = 'Carregando...') {
        const container = document.getElementById(containerId);
        if (!container) return;
        
        container.innerHTML = `
            <div class="loading-state">
                <div class="loading-spinner"></div>
                <p style="color: var(--text-secondary); font-size: var(--font-size-sm);">${message}</p>
            </div>
        `;
    },

    /**
     * Remove spinner
     */
    hideSpinner: function(containerId) {
        const container = document.getElementById(containerId);
        if (!container) return;
        container.innerHTML = '';
    }
};

// Exportar para uso global
window.FinanceiroLoader = FinanceiroLoader;
