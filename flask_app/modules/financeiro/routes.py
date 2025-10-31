"""Rotas do módulo Financeiro."""

from flask import render_template, request
from flask_app.utils.data_loader import load_json_data
from . import financeiro_bp
from datetime import datetime


@financeiro_bp.route("/dashboard")
def dashboard():
    """Dashboard Executivo Financeiro - Visão consolidada."""
    # Ano padrão: ano atual
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    
    # Carrega dados de todas as fontes para consolidar
    dre = load_json_data("financeiro", "dre.json")
    metas = load_json_data("financeiro", "metas.json")
    fluxo = load_json_data("financeiro", "fluxo_caixa.json")
    receber = load_json_data("financeiro", "contas_receber.json")
    pagar = load_json_data("financeiro", "contas_pagar.json")
    
    return render_template(
        "financeiro/dashboard.html",
        dre=dre,
        metas=metas,
        fluxo=fluxo,
        receber=receber,
        pagar=pagar,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        module="financeiro",
        active_page="dashboard"
    )


@financeiro_bp.route("/faturamento")
def faturamento():
    """Tela de Faturamento - Análise de receitas e metas."""
    # Ano padrão: ano atual
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    
    metas = load_json_data("financeiro", "metas.json")
    dre = load_json_data("financeiro", "dre.json")
    
    return render_template(
        "financeiro/faturamento.html",
        metas=metas,
        dre=dre,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        module="financeiro",
        active_page="faturamento"
    )


@financeiro_bp.route("/fluxo-caixa")
def fluxo_caixa():
    """Tela de Fluxo de Caixa - Análise de entradas e saídas."""
    # Ano padrão: ano atual
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    
    fluxo = load_json_data("financeiro", "fluxo_caixa.json")
    receber = load_json_data("financeiro", "contas_receber.json")
    pagar = load_json_data("financeiro", "contas_pagar.json")
    dre = load_json_data("financeiro", "dre.json")
    
    # Processar dados mensais para análise de lucro operacional
    # Simulando 12 meses de dados (em produção, viria do DRE com dataPago)
    meses_dados = []
    meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    
    # Dados simulados baseados no DRE atual (em produção, processar de dre.json com filtros)
    # Vamos forçar alguns meses negativos para testar o gráfico
    variacoes_customizadas = [
        1.15,   # Jan - positivo
        0.75,   # Fev - negativo (custos maiores)
        1.05,   # Mar - positivo
        0.85,   # Abr - negativo
        1.20,   # Mai - positivo
        0.95,   # Jun - levemente positivo
        1.10,   # Jul - positivo
        0.70,   # Ago - negativo (pior mês)
        1.25,   # Set - positivo
        0.90,   # Out - levemente negativo
        1.08,   # Nov - positivo
        1.18    # Dez - positivo
    ]
    
    for i, mes in enumerate(meses_nomes):
        # Usar variações customizadas
        variacao_receita = variacoes_customizadas[i]
        # Custos sobem mais em meses ruins
        variacao_custo = 1.3 if variacao_receita < 0.9 else 1.0
        
        receita_op = dre.get('receita_operacional', 475000) * variacao_receita
        custo_var = abs(dre.get('custos_operacionais', 215000)) * variacao_custo
        despesas_fixas = abs(dre.get('despesas_operacionais', 102500))  # Fixo não varia muito
        
        margem_contrib = receita_op - custo_var
        lucro_op = margem_contrib - despesas_fixas
        perc_lucro = (lucro_op / receita_op * 100) if receita_op > 0 else 0
        
        meses_dados.append({
            'mes': mes,
            'receita_operacional': receita_op,
            'custo_variavel': custo_var,
            'margem_contribuicao': margem_contrib,
            'despesas_fixas': despesas_fixas,
            'lucro_operacional': lucro_op,
            'percentual_lucro': perc_lucro
        })
    
    return render_template(
        "financeiro/fluxo_caixa.html",
        fluxo=fluxo,
        receber=receber,
        pagar=pagar,
        dre=dre,
        meses_dados=meses_dados,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        module="financeiro",
        active_page="fluxo_caixa"
    )


@financeiro_bp.route("/posicao-financeira")
def posicao_financeira():
    """Tela de Posição Financeira - Contas a Pagar e Receber."""
    receber = load_json_data("financeiro", "contas_receber.json")
    pagar = load_json_data("financeiro", "contas_pagar.json")
    fluxo = load_json_data("financeiro", "fluxo_caixa.json")
    
    return render_template(
        "financeiro/posicao_financeira.html",
        receber=receber,
        pagar=pagar,
        fluxo=fluxo,
        module="financeiro",
        active_page="posicao_financeira"
    )


@financeiro_bp.route("/dre")
def dre():
    """Tela de DRE - Demonstração do Resultado do Exercício."""
    dre = load_json_data("financeiro", "dre.json")
    
    return render_template(
        "financeiro/dre.html",
        dados=dre,
        module="financeiro",
        active_page="dre"
    )


@financeiro_bp.route("/receitas-metas")
def receitas_metas():
    """Tela de Receitas vs Metas - Análise de performance."""
    metas = load_json_data("financeiro", "metas.json")
    dre = load_json_data("financeiro", "dre.json")
    
    return render_template(
        "financeiro/receitas_metas.html",
        metas=metas,
        dre=dre,
        module="financeiro",
        active_page="receitas_metas"
    )


@financeiro_bp.route("/despesas-custos")
def despesas_custos():
    """Tela de Despesas e Custos - Análise detalhada."""
    dre = load_json_data("financeiro", "dre.json")
    despesas = load_json_data("financeiro", "despesas.json")
    
    return render_template(
        "financeiro/despesas_custos.html",
        dre=dre,
        despesas=despesas,
        module="financeiro",
        active_page="despesas_custos"
    )


@financeiro_bp.route("/motoristas")
def motoristas():
    """Tela de Análise de Motoristas - Performance Operacional."""
    dados = load_json_data("financeiro", "motoristas.json")
    
    return render_template(
        "financeiro/motoristas.html",
        dados=dados,
        module="financeiro",
        active_page="motoristas"
    )
