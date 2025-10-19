/**
 * Portal Cercargo - Script de Login
 * Gerencia autenticação e interações da tela de login
 */

document.addEventListener('DOMContentLoaded', function() {
    initializeLogin();
});

function initializeLogin() {
    const togglePassword = document.getElementById('togglePassword');
    const passwordInput = document.getElementById('password');
    const loginForm = document.getElementById('loginForm');

    // Toggle de visibilidade da senha
    if (togglePassword && passwordInput) {
        togglePassword.addEventListener('click', function() {
            const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordInput.setAttribute('type', type);
            this.classList.toggle('fa-eye');
            this.classList.toggle('fa-eye-slash');
        });
    }

    // Submissão do formulário
    if (loginForm) {
        loginForm.addEventListener('submit', handleFormSubmit);
    }
}

/**
 * Manipulador de submissão do formulário de login
 */
async function handleFormSubmit(e) {
    e.preventDefault();

    const email = document.getElementById('email').value.trim();
    const password = document.getElementById('password').value;
    const button = this.querySelector('.btn-login');

    // Validação
    if (!email || !password) {
        showAlert('Por favor, preencha todos os campos.', 'error');
        return;
    }

    // Validar formato de email
    if (!isValidEmail(email)) {
        showAlert('Por favor, insira um email válido.', 'error');
        return;
    }

    // Estado de carregamento
    setButtonLoading(button, true);

    try {
        // Enviar dados para o servidor
        const response = await fetch('/api/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                email: email, 
                password: password 
            })
        });

        const data = await response.json();

        if (response.ok) {
            showAlert('Login realizado com sucesso! Redirecionando...', 'success');
            setTimeout(() => {
                window.location.href = data.redirect || '/dashboard';
            }, 1500);
        } else {
            showAlert(data.message || 'Erro ao fazer login. Tente novamente.', 'error');
        }
    } catch (error) {
        console.error('Erro de conexão:', error);
        showAlert('Erro de conexão. Verifique sua internet e tente novamente.', 'error');
    } finally {
        setButtonLoading(button, false);
    }
}

/**
 * Exibe uma mensagem de alerta
 */
function showAlert(message, type = 'error') {
    const alertContainer = document.getElementById('alert-container');
    
    if (!alertContainer) return;

    const alert = document.createElement('div');
    const iconClass = type === 'error' ? 'fa-exclamation-circle' : 'fa-check-circle';
    
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `<i class="fas ${iconClass}"></i> ${message}`;
    alert.style.display = 'block';
    
    alertContainer.innerHTML = '';
    alertContainer.appendChild(alert);

    // Auto-remover alertas de sucesso após 3 segundos
    if (type === 'success') {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transition = 'opacity 0.3s ease';
            setTimeout(() => alert.remove(), 300);
        }, 3000);
    }
}

/**
 * Alterna estado de carregamento do botão
 */
function setButtonLoading(button, isLoading) {
    if (!button) return;

    if (isLoading) {
        button.classList.add('loading');
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i><span>Entrando...</span>';
    } else {
        button.classList.remove('loading');
        button.disabled = false;
        button.innerHTML = '<i class="fas fa-sign-in-alt"></i><span>Entrar</span>';
    }
}

/**
 * Valida formato de email
 */
function isValidEmail(email) {
    const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return regex.test(email);
}

/**
 * Limpa erros de validação
 */
function clearErrors() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        alert.style.display = 'none';
    });
}

// Limpar erro ao focar no campo de email
const emailInput = document.getElementById('email');
if (emailInput) {
    emailInput.addEventListener('focus', clearErrors);
}

// Limpar erro ao focar no campo de senha
const passwordInput = document.getElementById('password');
if (passwordInput) {
    passwordInput.addEventListener('focus', clearErrors);
}

// Enter no último campo para submeter formulário
if (passwordInput) {
    passwordInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            document.getElementById('loginForm').submit();
        }
    });
}
