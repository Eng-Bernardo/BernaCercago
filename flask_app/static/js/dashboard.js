/**
 * Dashboard JavaScript
 * Funcionalidades do dashboard principal
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard carregado');
    initDashboard();
});

/**
 * Inicializa funcionalidades do dashboard
 */
function initDashboard() {
    setupMenu();
    setupSubmenu();
    setupLogout();
    setupNewRequest();
    setupCardAnimations();
}

/**
 * Configura menu hamburger
 */
function setupMenu() {
    const menuToggle = document.getElementById('menuToggle');
    const navbarMenu = document.getElementById('navbarMenu');
    
    if (menuToggle) {
        menuToggle.addEventListener('click', function() {
            navbarMenu.classList.toggle('active');
        });
    }

    // Fechar menu ao clicar fora
    document.addEventListener('click', function(e) {
        if (!e.target.closest('.navbar')) {
            navbarMenu.classList.remove('active');
        }
    });
}

/**
 * Configura submenu em mobile
 */
function setupSubmenu() {
    const menuToggleLinks = document.querySelectorAll('.menu-toggle-link');
    
    menuToggleLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            // Se for mobile
            if (window.innerWidth <= 767) {
                e.preventDefault();
                const menuItem = this.parentElement;
                menuItem.classList.toggle('open');
            }
        });
    });

    // Ao redimensionar, resetar estado do menu
    window.addEventListener('resize', function() {
        if (window.innerWidth > 767) {
            document.querySelectorAll('.menu-item').forEach(item => {
                item.classList.remove('open');
            });
            document.getElementById('navbarMenu').classList.remove('active');
        }
    });
}

/**
 * Configura logout
 */
function setupLogout() {
    const logoutBtn = document.querySelector('.logout-btn');
    
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function(e) {
            e.preventDefault();
            handleLogout();
        });
    }
}

/**
 * Configura botão de nova solicitação
 */
function setupNewRequest() {
    const newRequestBtn = document.querySelector('.btn-new-request');
    
    if (newRequestBtn) {
        newRequestBtn.addEventListener('click', function(e) {
            e.preventDefault();
            openNewRequestModal();
        });
    }
}

/**
 * Trata logout do usuário
 */
function handleLogout() {
    if (confirm('Tem certeza que deseja sair?')) {
        // Limpar dados da sessão/localStorage se necessário
        localStorage.removeItem('userToken');
        window.location.href = '/';
    }
}

/**
 * Abre modal de nova solicitação
 */
function openNewRequestModal() {
    // TODO: Implementar modal de nova solicitação
    console.log('Modal de nova solicitação');
    alert('Funcionalidade de nova solicitação em desenvolvimento');
}

/**
 * Função para atualizar dados do dashboard
 */
function updateDashboardData() {
    // TODO: Fazer requisição para atualizar dados
    console.log('Atualizando dados do dashboard...');
}

/**
 * Função para formatar moeda
 */
function formatCurrency(value) {
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    }).format(value);
}

/**
 * Função para formatar percentual
 */
function formatPercentage(value) {
    return `${value.toFixed(2)}%`;
}

/**
 * Adiciona animação ao hover dos cards
 */
function setupCardAnimations() {
    const cards = document.querySelectorAll('.card');
    
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-6px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
}
