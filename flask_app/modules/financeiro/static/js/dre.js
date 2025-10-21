// Inicializador simples para animações ou interações futuras na página de DRE

document.addEventListener('DOMContentLoaded', () => {
    const highlightRow = document.querySelector('.data-table tbody tr:last-child');
    if (highlightRow) {
        highlightRow.classList.add('dre-total');
    }
});
