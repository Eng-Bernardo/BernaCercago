/**
 * Gestão de Metas - JavaScript
 * CRUD completo de metas mensais
 */

// Estado da aplicação
let metas = [];
let editingMetaId = null;

// Nomes dos meses em português
const MESES_NOMES = {
    1: 'Janeiro',
    2: 'Fevereiro',
    3: 'Março',
    4: 'Abril',
    5: 'Maio',
    6: 'Junho',
    7: 'Julho',
    8: 'Agosto',
    9: 'Setembro',
    10: 'Outubro',
    11: 'Novembro',
    12: 'Dezembro'
};

// Elementos DOM
const modalOverlay = document.getElementById('modal-overlay');
const modal = document.getElementById('modal-meta');
const modalTitle = document.getElementById('modal-title');
const formMeta = document.getElementById('form-meta');
const btnAddMeta = document.getElementById('btn-add-meta');
const btnCancel = document.getElementById('btn-cancel');
const modalClose = document.getElementById('modal-close');
const metasList = document.getElementById('metas-list');
const emptyState = document.getElementById('empty-state');
const loading = document.getElementById('loading');
const alertContainer = document.getElementById('alert-container');

// Inicialização
document.addEventListener('DOMContentLoaded', () => {
    loadMetas();
    setupEventListeners();
});

// Event Listeners
function setupEventListeners() {
    btnAddMeta.addEventListener('click', openAddModal);
    btnCancel.addEventListener('click', closeModal);
    modalClose.addEventListener('click', closeModal);
    modalOverlay.addEventListener('click', closeModal);
    formMeta.addEventListener('submit', handleSubmit);
}

// Carregar metas da API
async function loadMetas() {
    try {
        showLoading(true);
        hideAlert();

        const response = await fetch('/financeiro/api/metas');
        const result = await response.json();

        if (!result.success) {
            throw new Error(result.error || 'Erro ao carregar metas');
        }

        metas = result.data;
        renderMetas();
    } catch (error) {
        console.error('Erro ao carregar metas:', error);
        showAlert('Erro ao carregar metas: ' + error.message, 'error');
    } finally {
        showLoading(false);
    }
}

// Renderizar lista de metas
function renderMetas() {
    if (!metas || metas.length === 0) {
        metasList.innerHTML = '';
        emptyState.style.display = 'block';
        return;
    }

    emptyState.style.display = 'none';
    
    let html = '';
    
    metas.forEach(anoData => {
        const { ano, meses } = anoData;
        
        html += `
            <div class="ano-section">
                <div class="ano-header" onclick="toggleAno(this)">
                    <span><i class="fas fa-calendar-alt"></i> ${ano}</span>
                    <div>
                        <span style="font-weight: 400; font-size: 14px; margin-right: 16px;">
                            ${meses.length} ${meses.length === 1 ? 'meta cadastrada' : 'metas cadastradas'}
                        </span>
                        <i class="fas fa-chevron-down toggle-icon"></i>
                    </div>
                </div>
                <div class="ano-body">
                    <table class="metas-table">
                        <thead>
                            <tr>
                                <th>Mês</th>
                                <th class="text-right">Valor da Meta</th>
                                <th class="text-center" style="width: 100px;">Ações</th>
                            </tr>
                        </thead>
                        <tbody>
        `;
        
        meses.forEach(meta => {
            const valorFormatado = formatCurrency(meta.valor);
            
            html += `
                <tr>
                    <td>${meta.mes_nome}</td>
                    <td class="text-right meta-valor">${valorFormatado}</td>
                    <td class="text-center">
                        <div class="meta-actions">
                            <button class="btn-icon edit" onclick="editMeta(${meta.id}, ${ano}, ${meta.mes}, ${meta.valor})" title="Editar">
                                <i class="fas fa-edit"></i>
                            </button>
                            <button class="btn-icon delete" onclick="deleteMeta(${meta.id}, '${meta.mes_nome}/${ano}')" title="Excluir">
                                <i class="fas fa-trash-alt"></i>
                            </button>
                        </div>
                    </td>
                </tr>
            `;
        });
        
        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    });
    
    metasList.innerHTML = html;
}

// Toggle ano (expandir/colapsar)
function toggleAno(header) {
    const body = header.nextElementSibling;
    body.classList.toggle('collapsed');
    header.classList.toggle('collapsed');
}

// Abrir modal para adicionar
function openAddModal() {
    editingMetaId = null;
    modalTitle.textContent = 'Nova Meta';
    formMeta.reset();
    
    // Definir ano atual por padrão
    const currentYear = new Date().getFullYear();
    document.getElementById('meta-ano').value = currentYear;
    
    // Habilitar campos
    document.getElementById('meta-ano').disabled = false;
    document.getElementById('meta-mes').disabled = false;
    
    openModal();
}

// Abrir modal para editar
function editMeta(id, ano, mes, valor) {
    editingMetaId = id;
    modalTitle.textContent = 'Editar Meta';
    
    document.getElementById('meta-id').value = id;
    document.getElementById('meta-ano').value = ano;
    document.getElementById('meta-mes').value = mes;
    document.getElementById('meta-valor').value = valor;
    
    // Desabilitar campos de ano e mês na edição
    document.getElementById('meta-ano').disabled = true;
    document.getElementById('meta-mes').disabled = true;
    
    openModal();
}

// Deletar meta
async function deleteMeta(id, periodo) {
    if (!confirm(`Tem certeza que deseja excluir a meta de ${periodo}?`)) {
        return;
    }

    try {
        const response = await fetch(`/financeiro/api/metas/${id}`, {
            method: 'DELETE',
            headers: {
                'Content-Type': 'application/json'
            }
        });

        const result = await response.json();

        if (!result.success) {
            throw new Error(result.error || 'Erro ao excluir meta');
        }

        showAlert('Meta excluída com sucesso!', 'success');
        await loadMetas();
    } catch (error) {
        console.error('Erro ao excluir meta:', error);
        showAlert('Erro ao excluir meta: ' + error.message, 'error');
    }
}

// Submeter formulário
async function handleSubmit(e) {
    e.preventDefault();
    hideAlert();

    const ano = document.getElementById('meta-ano').value;
    const mes = document.getElementById('meta-mes').value;
    const valor = document.getElementById('meta-valor').value;

    if (!ano || !mes || !valor) {
        showAlert('Por favor, preencha todos os campos obrigatórios.', 'error');
        return;
    }

    const btnSave = document.getElementById('btn-save');
    btnSave.disabled = true;
    btnSave.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> Salvando...';

    try {
        let url = '/financeiro/api/metas';
        let method = 'POST';
        let body = { ano, mes, valor: parseInt(valor) };

        if (editingMetaId) {
            url = `/financeiro/api/metas/${editingMetaId}`;
            method = 'PUT';
            body = { valor: parseInt(valor) };
        }

        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(body)
        });

        const result = await response.json();

        if (!result.success) {
            throw new Error(result.error || 'Erro ao salvar meta');
        }

        showAlert(
            editingMetaId ? 'Meta atualizada com sucesso!' : 'Meta criada com sucesso!',
            'success'
        );
        
        closeModal();
        await loadMetas();
    } catch (error) {
        console.error('Erro ao salvar meta:', error);
        showAlert('Erro ao salvar meta: ' + error.message, 'error');
    } finally {
        btnSave.disabled = false;
        btnSave.innerHTML = '<i class="fas fa-check"></i> Salvar';
    }
}

// Abrir modal
function openModal() {
    modalOverlay.classList.add('active');
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
}

// Fechar modal
function closeModal() {
    modalOverlay.classList.remove('active');
    modal.classList.remove('active');
    document.body.style.overflow = '';
    formMeta.reset();
    editingMetaId = null;
    
    // Re-habilitar campos
    document.getElementById('meta-ano').disabled = false;
    document.getElementById('meta-mes').disabled = false;
}

// Mostrar/ocultar loading
function showLoading(show) {
    loading.style.display = show ? 'block' : 'none';
}

// Mostrar alerta
function showAlert(message, type = 'success') {
    hideAlert();
    
    const alert = document.createElement('div');
    alert.className = `alert ${type} show`;
    alert.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
        ${message}
    `;
    
    alertContainer.appendChild(alert);
    
    setTimeout(() => {
        hideAlert();
    }, 5000);
}

// Ocultar alerta
function hideAlert() {
    alertContainer.innerHTML = '';
}

// Formatar moeda
function formatCurrency(value) {
    if (!value && value !== 0) return 'R$ 0,00';
    
    return new Intl.NumberFormat('pt-BR', {
        style: 'currency',
        currency: 'BRL',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(value);
}
