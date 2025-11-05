/**
 * DASHBOARD EXECUTIVO - CERCARGO
 * JavaScript para renderização de gráficos
 * Paleta: Verde Padrão (#006B3F e variações)
 * Chart.js com rótulos centralizados
 */

// ============================================
// CONFIGURAÇÕES GLOBAIS
// ============================================

// Paleta de Cores - Seguindo padrão Financeiro
const COLORS = {
    primary: '#2563eb',
    primaryLight: '#3b82f6',
    primaryDark: '#1d4ed8',
    blue50: '#eff6ff',
    blue100: '#dbeafe',
    blue200: '#bfdbfe',
    blue300: '#93c5fd',
    blue400: '#60a5fa',
    blue500: '#3b82f6',
    blue600: '#2563eb',
    blue700: '#1d4ed8',
    blue800: '#1e40af',
    blue900: '#1e3a8a',
    success: '#10b981',
    warning: '#f59e0b',
    danger: '#ef4444',
    info: '#3b82f6',
    gray300: '#d1d5db',
    gray500: '#6b7280',
    gray700: '#374151'
};

// Array de cores azul para variações
const BLUE_PALETTE = [
    COLORS.blue600,
    COLORS.blue500,
    COLORS.blue700,
    COLORS.blue400,
    COLORS.blue800,
    COLORS.primaryLight,
    COLORS.blue300,
    COLORS.primary,
    COLORS.blue900,
    COLORS.primaryDark
];

// Configuração padrão de plugins para rótulos centralizados
Chart.register(ChartDataLabels);

const defaultDatalabelsConfig = {
    color: '#fff',
    font: {
        weight: 'bold',
        size: 11
    },
    anchor: 'center',
    align: 'center',
    formatter: (value, context) => {
        if (value === 0 || value === null) return '';
        
        // Formatar valores grandes
        if (Math.abs(value) >= 1000) {
            return (value / 1000).toFixed(0) + 'k';
        }
        return value.toLocaleString('pt-BR', {
            minimumFractionDigits: 0,
            maximumFractionDigits: 0
        });
    }
};

// Configuração padrão de tooltips
const defaultTooltipConfig = {
    backgroundColor: 'rgba(0, 0, 0, 0.8)',
    titleFont: { size: 13, weight: 'bold' },
    bodyFont: { size: 12 },
    padding: 12,
    cornerRadius: 8,
    displayColors: true,
    callbacks: {
        label: function(context) {
            let label = context.dataset.label || '';
            if (label) {
                label += ': ';
            }
            
            const value = context.parsed.y || context.parsed;
            label += 'R$ ' + value.toLocaleString('pt-BR', {
                minimumFractionDigits: 0,
                maximumFractionDigits: 0
            });
            
            return label;
        }
    }
};

// ============================================
// FUNÇÃO AUXILIAR: FORMATAR MOEDA
// ============================================

function formatarMoeda(valor) {
    return 'R$ ' + valor.toLocaleString('pt-BR', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    });
}

// ============================================
// GRÁFICO 1: FATURAMENTO X CUSTOS MENSAL
// ============================================

function renderFaturamentoMensalChart() {
    const ctx = document.getElementById('faturamentoMensalChart');
    if (!ctx) return;

    const data = dashboardData.faturamentoMensal;

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.labels,
            datasets: [
                {
                    label: 'Faturamento',
                    data: data.valores,
                    backgroundColor: COLORS.blue600,
                    borderColor: COLORS.blue700,
                    borderWidth: 1,
                    borderRadius: 6,
                    barPercentage: 0.7,
                    order: 2
                },
                {
                    label: 'Custos',
                    data: data.custos,
                    backgroundColor: COLORS.danger,
                    borderColor: '#DC2626',
                    borderWidth: 1,
                    borderRadius: 6,
                    barPercentage: 0.7,
                    order: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top',
                    align: 'end',
                    labels: {
                        boxWidth: 12,
                        boxHeight: 12,
                        padding: 15,
                        font: { size: 12, weight: '600' },
                        usePointStyle: true,
                        pointStyle: 'circle'
                    }
                },
                tooltip: defaultTooltipConfig,
                datalabels: {
                    ...defaultDatalabelsConfig,
                    formatter: (value) => {
                        if (value === 0) return '';
                        return (value / 1000).toFixed(0) + 'k';
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        font: { size: 11, weight: '500' },
                        color: COLORS.gray700
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: {
                        color: COLORS.gray300,
                        drawBorder: false
                    },
                    ticks: {
                        font: { size: 11 },
                        color: COLORS.gray500,
                        callback: function(value) {
                            return 'R$ ' + (value / 1000).toFixed(0) + 'k';
                        }
                    }
                }
            }
        }
    });
}

// ============================================
// GRÁFICO 2: COMPOSIÇÃO DA RECEITA (PIZZA)
// ============================================

function renderComposicaoReceitaChart() {
    const ctx = document.getElementById('composicaoReceitaChart');
    if (!ctx) return;

    const data = dashboardData.composicaoReceita;

    new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.labels,
            datasets: [{
                data: data.valores,
                backgroundColor: BLUE_PALETTE.slice(0, data.labels.length),
                borderWidth: 2,
                borderColor: '#fff',
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: {
                        boxWidth: 12,
                        boxHeight: 12,
                        padding: 12,
                        font: { size: 11, weight: '500' },
                        usePointStyle: true,
                        pointStyle: 'circle'
                    }
                },
                tooltip: {
                    ...defaultTooltipConfig,
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            
                            return `${label}: R$ ${value.toLocaleString('pt-BR', {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0
                            })} (${percentage}%)`;
                        }
                    }
                },
                datalabels: {
                    color: '#fff',
                    font: { weight: 'bold', size: 11 },
                    formatter: (value, context) => {
                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                        const percentage = ((value / total) * 100);
                        
                        // Só mostrar label se >= 5%
                        if (percentage >= 5) {
                            return percentage.toFixed(1) + '%';
                        }
                        return '';
                    }
                }
            }
        }
    });
}

// ============================================
// GRÁFICO 3: MARGEM OPERACIONAL MENSAL (LINHA)
// ============================================

function renderMargemMensalChart() {
    const ctx = document.getElementById('margemMensalChart');
    if (!ctx) return;

    const data = dashboardData.margemMensal;

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [{
                label: 'Margem Operacional (%)',
                data: data.valores,
                borderColor: COLORS.blue600,
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointRadius: 5,
                pointBackgroundColor: COLORS.blue600,
                pointBorderColor: '#fff',
                pointBorderWidth: 2,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    ...defaultTooltipConfig,
                    callbacks: {
                        label: function(context) {
                            return 'Margem: ' + context.parsed.y.toFixed(1) + '%';
                        }
                    }
                },
                datalabels: {
                    color: COLORS.gray700,
                    font: { weight: 'bold', size: 10 },
                    anchor: 'end',
                    align: 'top',
                    offset: 4,
                    formatter: (value) => {
                        if (value === 0 || value === null) return '';
                        return value.toFixed(1) + '%';
                    }
                }
            },
            scales: {
                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        font: { size: 11, weight: '500' },
                        color: COLORS.gray700
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: {
                        color: COLORS.gray300,
                        drawBorder: false
                    },
                    ticks: {
                        font: { size: 11 },
                        color: COLORS.gray500,
                        callback: function(value) {
                            return value.toFixed(0) + '%';
                        }
                    }
                }
            }
        }
    });
}

// ============================================
// GRÁFICO 4: TOP 10 CLIENTES (HORIZONTAL)
// ============================================

function renderTopClientesChart() {
    const ctx = document.getElementById('topClientesChart');
    if (!ctx) return;

    const clientes = dashboardData.topClientes;
    const labels = clientes.map(c => c.nome);
    const valores = clientes.map(c => c.valor);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Faturamento',
                data: valores,
                backgroundColor: BLUE_PALETTE.slice(0, labels.length),
                borderWidth: 0,
                borderRadius: 6,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleFont: { size: 13, weight: 'bold' },
                    bodyFont: { size: 12 },
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: true,
                    callbacks: {
                        label: function(context) {
                            const value = context.parsed.x;
                            return 'Faturamento: R$ ' + value.toLocaleString('pt-BR', {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0
                            });
                        }
                    }
                },
                datalabels: {
                    anchor: 'end',
                    align: 'start',  // 'start' coloca no início da barra (dentro)
                    color: '#fff',
                    font: {
                        size: 12,
                        weight: 'bold'
                    },
                    formatter: (value) => {
                        if (value === 0) return '';
                        return 'R$ ' + value.toLocaleString('pt-BR', {
                            minimumFractionDigits: 0,
                            maximumFractionDigits: 0
                        });
                    },
                    padding: {
                        left: 8
                    }
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    grid: {
                        color: COLORS.gray300,
                        drawBorder: false
                    },
                    ticks: {
                        font: { size: 10 },
                        color: COLORS.gray500,
                        callback: function(value) {
                            return 'R$ ' + (value / 1000).toFixed(0) + 'k';
                        }
                    }
                },
                y: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        font: { size: 10, weight: '500' },
                        color: COLORS.gray700,
                        crossAlign: 'far'
                    }
                }
            }
        }
    });
}

// ============================================
// GRÁFICO 5: TOP DESPESAS (HORIZONTAL)
// ============================================

function renderTopDespesasChart() {
    const ctx = document.getElementById('topDespesasChart');
    if (!ctx) return;

    const despesas = dashboardData.topDespesas;
    const labels = despesas.map(d => d.categoria);
    const valores = despesas.map(d => d.valor);

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Valor',
                data: valores,
                backgroundColor: COLORS.warning,
                borderWidth: 0,
                borderRadius: 6,
                barPercentage: 0.7
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleFont: { size: 13, weight: 'bold' },
                    bodyFont: { size: 12 },
                    padding: 12,
                    cornerRadius: 8,
                    displayColors: true,
                    callbacks: {
                        label: function(context) {
                            const value = context.parsed.x;
                            return 'Despesa: R$ ' + value.toLocaleString('pt-BR', {
                                minimumFractionDigits: 0,
                                maximumFractionDigits: 0
                            });
                        }
                    }
                },
                datalabels: {
                    anchor: 'end',
                    align: 'start',  // 'start' coloca no início da barra (dentro)
                    color: '#fff',
                    font: {
                        size: 12,
                        weight: 'bold'
                    },
                    formatter: (value) => {
                        if (value === 0) return '';
                        return 'R$ ' + value.toLocaleString('pt-BR', {
                            minimumFractionDigits: 0,
                            maximumFractionDigits: 0
                        });
                    },
                    padding: {
                        left: 8
                    }
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    grid: {
                        color: COLORS.gray300,
                        drawBorder: false
                    },
                    ticks: {
                        font: { size: 10 },
                        color: COLORS.gray500,
                        callback: function(value) {
                            return 'R$ ' + (value / 1000).toFixed(0) + 'k';
                        }
                    }
                },
                y: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        font: { size: 10, weight: '500' },
                        color: COLORS.gray700,
                        crossAlign: 'far'
                    }
                }
            }
        }
    });
}

// ============================================
// INICIALIZAÇÃO
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Inicializando Dashboard Executivo...');
    
    // Renderizar todos os gráficos
    renderFaturamentoMensalChart();
    renderComposicaoReceitaChart();
    renderMargemMensalChart();
    renderTopClientesChart();
    renderTopDespesasChart();
    
    console.log('✅ Dashboard Executivo carregado com sucesso!');
    
    // Remover skeleton loading após 500ms
    setTimeout(() => {
        document.querySelectorAll('.skeleton').forEach(el => {
            el.classList.remove('skeleton');
        });
    }, 500);
});
