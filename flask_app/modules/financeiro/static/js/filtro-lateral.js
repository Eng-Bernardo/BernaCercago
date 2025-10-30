/**
 * Sistema de Filtro Lateral Deslizante
 * Controla a abertura/fechamento do sidebar de filtros
 */

class FiltroLateral {
    constructor() {
        this.sidebar = null;
        this.overlay = null;
        this.openButton = null;
        this.closeButton = null;
        this.applyButton = null;
        this.clearButton = null;
        this.filterBadge = null;
        this.activeFilters = {};
        this.onApplyCallback = null;
    }

    /**
     * Inicializa o sistema de filtros
     */
    init() {
        this.sidebar = document.getElementById('filterSidebar');
        this.overlay = document.getElementById('filterOverlay');
        this.openButton = document.getElementById('btnOpenFilters');
        this.closeButton = document.getElementById('btnCloseFilters');
        this.applyButton = document.getElementById('btnApplyFilters');
        this.clearButton = document.getElementById('btnClearFilters');
        this.filterBadge = document.getElementById('filterBadge');

        if (!this.sidebar || !this.overlay) {
            console.error('Elementos de filtro não encontrados');
            return;
        }

        this.attachEventListeners();
        this.updateBadge();
    }

    /**
     * Anexa event listeners
     */
    attachEventListeners() {
        // Abrir filtros
        if (this.openButton) {
            this.openButton.addEventListener('click', () => this.open());
        }

        // Fechar filtros
        if (this.closeButton) {
            this.closeButton.addEventListener('click', () => this.close());
        }

        // Fechar ao clicar no overlay
        this.overlay.addEventListener('click', () => this.close());

        // Aplicar filtros
        if (this.applyButton) {
            this.applyButton.addEventListener('click', () => this.apply());
        }

        // Limpar filtros
        if (this.clearButton) {
            this.clearButton.addEventListener('click', () => this.clear());
        }

        // Fechar com ESC
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen()) {
                this.close();
            }
        });

        // Prevenir scroll do body quando sidebar aberto
        this.sidebar.addEventListener('transitionend', () => {
            if (this.isOpen()) {
                document.body.style.overflow = 'hidden';
            } else {
                document.body.style.overflow = '';
            }
        });
    }

    /**
     * Abre o sidebar
     */
    open() {
        this.overlay.classList.add('active');
        this.sidebar.classList.add('active');
        
        // Foca no primeiro campo
        setTimeout(() => {
            const firstInput = this.sidebar.querySelector('input, select');
            if (firstInput) {
                firstInput.focus();
            }
        }, 400);
    }

    /**
     * Fecha o sidebar
     */
    close() {
        this.overlay.classList.remove('active');
        this.sidebar.classList.remove('active');
    }

    /**
     * Verifica se está aberto
     */
    isOpen() {
        return this.sidebar.classList.contains('active');
    }

    /**
     * Aplica os filtros
     */
    apply() {
        // Mostra loading
        const originalText = this.applyButton.innerHTML;
        this.applyButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Aplicando...';
        this.applyButton.disabled = true;

        // Coleta valores dos filtros
        this.collectFilters();

        // Executa callback se existir
        if (this.onApplyCallback && typeof this.onApplyCallback === 'function') {
            this.onApplyCallback(this.activeFilters);
        }

        // Atualiza badge
        this.updateBadge();

        // Simula processamento
        setTimeout(() => {
            this.applyButton.innerHTML = '<i class="fas fa-check"></i> Aplicado!';
            this.applyButton.classList.add('btn-success');

            setTimeout(() => {
                this.applyButton.innerHTML = originalText;
                this.applyButton.classList.remove('btn-success');
                this.applyButton.disabled = false;
                this.close();
                this.showNotification('Filtros aplicados com sucesso!', 'success');
            }, 1000);
        }, 800);
    }

    /**
     * Coleta os valores dos filtros
     */
    collectFilters() {
        this.activeFilters = {};

        // Selects
        const selects = this.sidebar.querySelectorAll('select');
        selects.forEach(select => {
            if (select.value && select.value !== '' && select.value !== 'todos') {
                this.activeFilters[select.name || select.id] = {
                    value: select.value,
                    label: select.options[select.selectedIndex].text
                };
            }
        });

        // Inputs de texto
        const textInputs = this.sidebar.querySelectorAll('input[type="text"], input[type="number"]');
        textInputs.forEach(input => {
            if (input.value && input.value.trim() !== '') {
                this.activeFilters[input.name || input.id] = {
                    value: input.value,
                    label: input.placeholder || input.name
                };
            }
        });

        // Inputs de data
        const dateInputs = this.sidebar.querySelectorAll('input[type="date"], input[type="month"]');
        dateInputs.forEach(input => {
            if (input.value) {
                this.activeFilters[input.name || input.id] = {
                    value: input.value,
                    label: input.labels && input.labels[0] ? input.labels[0].textContent : input.name
                };
            }
        });

        // Checkboxes marcados
        const checkboxes = this.sidebar.querySelectorAll('input[type="checkbox"]:checked');
        checkboxes.forEach(checkbox => {
            const key = checkbox.name || checkbox.id;
            if (!this.activeFilters[key]) {
                this.activeFilters[key] = { values: [], label: '' };
            }
            this.activeFilters[key].values.push(checkbox.value);
            this.activeFilters[key].label = checkbox.labels && checkbox.labels[0] ? checkbox.labels[0].textContent : key;
        });

        // Radios selecionados
        const radios = this.sidebar.querySelectorAll('input[type="radio"]:checked');
        radios.forEach(radio => {
            this.activeFilters[radio.name || radio.id] = {
                value: radio.value,
                label: radio.labels && radio.labels[0] ? radio.labels[0].textContent : radio.name
            };
        });

        // Range sliders
        const ranges = this.sidebar.querySelectorAll('input[type="range"]');
        ranges.forEach(range => {
            this.activeFilters[range.name || range.id] = {
                value: range.value,
                label: range.labels && range.labels[0] ? range.labels[0].textContent : range.name
            };
        });
    }

    /**
     * Limpa todos os filtros
     */
    clear() {
        // Reseta selects
        const selects = this.sidebar.querySelectorAll('select');
        selects.forEach(select => {
            select.selectedIndex = 0;
        });

        // Limpa inputs
        const inputs = this.sidebar.querySelectorAll('input[type="text"], input[type="number"], input[type="date"], input[type="month"]');
        inputs.forEach(input => {
            input.value = '';
        });

        // Desmarca checkboxes
        const checkboxes = this.sidebar.querySelectorAll('input[type="checkbox"]');
        checkboxes.forEach(checkbox => {
            checkbox.checked = false;
        });

        // Desmarca radios
        const radios = this.sidebar.querySelectorAll('input[type="radio"]');
        radios.forEach(radio => {
            radio.checked = false;
        });

        // Reseta ranges
        const ranges = this.sidebar.querySelectorAll('input[type="range"]');
        ranges.forEach(range => {
            range.value = range.min || 0;
        });

        // Limpa filtros ativos
        this.activeFilters = {};
        this.updateBadge();

        // Notifica
        this.showNotification('Filtros limpos', 'info');

        // Se tiver callback, executa para recarregar dados sem filtros
        if (this.onApplyCallback && typeof this.onApplyCallback === 'function') {
            this.onApplyCallback(this.activeFilters);
        }
    }

    /**
     * Atualiza o badge de filtros ativos
     */
    updateBadge() {
        if (!this.filterBadge) return;

        const count = Object.keys(this.activeFilters).length;
        
        if (count > 0) {
            this.filterBadge.textContent = count;
            this.filterBadge.style.display = 'flex';
        } else {
            this.filterBadge.style.display = 'none';
        }
    }

    /**
     * Define callback para quando aplicar filtros
     */
    onApply(callback) {
        this.onApplyCallback = callback;
    }

    /**
     * Obtém filtros ativos
     */
    getActiveFilters() {
        return this.activeFilters;
    }

    /**
     * Mostra notificação toast
     */
    showNotification(message, type = 'success') {
        // Remove notificação existente
        const existing = document.querySelector('.filter-notification');
        if (existing) {
            existing.remove();
        }

        // Cria notificação
        const notification = document.createElement('div');
        notification.className = `filter-notification filter-notification-${type}`;
        notification.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        `;

        // Adiciona ao body
        document.body.appendChild(notification);

        // Mostra com animação
        setTimeout(() => notification.classList.add('show'), 10);

        // Remove após 3s
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Instância global
const filtroLateral = new FiltroLateral();

// Inicializa quando DOM estiver pronto
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => filtroLateral.init());
} else {
    filtroLateral.init();
}

// Estilo para notificações (inline)
const notificationStyle = document.createElement('style');
notificationStyle.textContent = `
    .filter-notification {
        position: fixed;
        bottom: -100px;
        right: 2rem;
        background: white;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
        display: flex;
        align-items: center;
        gap: 0.75rem;
        z-index: 10000;
        transition: bottom 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        min-width: 280px;
    }

    .filter-notification.show {
        bottom: 2rem;
    }

    .filter-notification i {
        font-size: 1.25rem;
    }

    .filter-notification-success {
        border-left: 4px solid var(--success-color);
    }

    .filter-notification-success i {
        color: var(--success-color);
    }

    .filter-notification-error {
        border-left: 4px solid var(--danger-color);
    }

    .filter-notification-error i {
        color: var(--danger-color);
    }

    .filter-notification-info {
        border-left: 4px solid var(--info-color);
    }

    .filter-notification-info i {
        color: var(--info-color);
    }

    .filter-notification span {
        font-size: 0.9375rem;
        color: var(--text-primary);
        font-weight: 500;
    }
`;
document.head.appendChild(notificationStyle);
