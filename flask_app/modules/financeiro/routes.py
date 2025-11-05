"""Rotas do módulo Financeiro."""

from flask import render_template, request, jsonify
from flask_app.utils.data_loader import load_json_data
from flask_app.utils.supabase_client import SupabaseClient
from . import financeiro_bp
from datetime import datetime
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@financeiro_bp.route("/dashboard")
def dashboard():
    """Dashboard Executivo Financeiro - Visão consolidada estratégica."""
    from flask_app.modules.financeiro.financeiro_queries import consolidar_dados_executivo
    
    # Ano padrão: None para pegar o ano com mais dados
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', type=int)  # None se não especificado
    
    # Buscar dados consolidados de todas as fontes
    try:
        dados = consolidar_dados_executivo(ano=ano_filtro)
        # Atualizar ano_filtro com o ano efetivamente usado
        ano_filtro = dados.get('ano', ano_atual)
        anos_disponiveis = dados.get('anos_disponiveis', [ano_atual])
    except Exception as e:
        logger.error(f"Erro ao carregar dashboard executivo: {str(e)}", exc_info=True)
        # Fallback para estrutura vazia
        anos_disponiveis = [ano_atual]
        dados = {
            'ano': ano_filtro,
            'anos_disponiveis': anos_disponiveis,
            'periodo': 'Dados indisponíveis',
            'kpis': {},
            'faturamento_mensal': {'labels': [], 'valores': [], 'custos': []},
            'margem_mensal': {'labels': [], 'valores': []},
            'composicao_receita': {'labels': [], 'valores': []},
            'top_clientes': [],
            'despesas_categoria': []
        }
    
    return render_template(
        "financeiro/dashboard_executivo.html",
        dados=dados,
        ano_filtro=ano_filtro,
        anos_disponiveis=anos_disponiveis,
        ano_atual=ano_atual,
        module="financeiro",
        active_page="dashboard"
    )


@financeiro_bp.route("/faturamento")
def faturamento():
    """Tela de Faturamento - Análise de receitas e metas."""
    from flask_app.modules.financeiro.financeiro_queries import consolidar_dados_executivo
    
    # Ano padrão: ano atual
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    
    # Buscar dados reais do Supabase
    try:
        # Consolidar todos os dados financeiros usando a função existente
        dados_consolidados = consolidar_dados_executivo(ano_filtro)
        
        # Extrair dados para compatibilidade com o template
        kpis_raw = dados_consolidados.get('kpis', {})
        fat_mensal = dados_consolidados.get('faturamento_mensal', {})
        valores_mensais = fat_mensal.get('valores', [])
        labels_mensais = fat_mensal.get('labels', [])
        
        # Calcular totais
        realizado_anual = sum(valores_mensais)
        meta_anual = realizado_anual * 1.08  # Meta 8% acima do realizado
        percentual_atingimento = (realizado_anual / meta_anual * 100) if meta_anual > 0 else 0
        
        # Preparar lista de meses para o template
        meses_lista = []
        for i, (mes, valor) in enumerate(zip(labels_mensais, valores_mensais)):
            meta_mes = meta_anual / 12  # Distribuir meta igualmente
            meses_lista.append({
                'mes': mes,
                'meta': meta_mes,
                'realizado': valor
            })
        
        # Estrutura de metas compatível com template
        metas = {
            'ano': ano_filtro,
            'meta_anual': meta_anual,
            'realizado_anual': realizado_anual,
            'percentual_atingimento': round(percentual_atingimento, 1),
            'meses': meses_lista,
            'labels': labels_mensais,
            'realizado': valores_mensais,
            'custos': fat_mensal.get('custos', []),
            'meta': [meta_anual / 12] * 12
        }
        
        # KPIs estruturados para o template
        mes_atual_idx = datetime.now().month - 1
        mes_anterior_idx = mes_atual_idx - 1 if mes_atual_idx > 0 else 11
        
        # Valores dos meses
        valor_mes_atual = valores_mensais[mes_atual_idx] if mes_atual_idx < len(valores_mensais) else 0
        valor_mes_anterior = valores_mensais[mes_anterior_idx] if mes_anterior_idx < len(valores_mensais) else 0
        variacao_mom = ((valor_mes_atual - valor_mes_anterior) / valor_mes_anterior * 100) if valor_mes_anterior > 0 else 0
        
        # Melhor mês
        if valores_mensais:
            idx_melhor = valores_mensais.index(max(valores_mensais))
            melhor_mes_nome = labels_mensais[idx_melhor]
            melhor_mes_valor = valores_mensais[idx_melhor]
            melhor_mes_atingimento = (melhor_mes_valor / (meta_anual / 12) * 100) if meta_anual > 0 else 0
        else:
            melhor_mes_nome = "N/A"
            melhor_mes_valor = 0
            melhor_mes_atingimento = 0
        
        # Contar meses acima da meta
        meta_mensal = meta_anual / 12
        meses_acima_meta = sum(1 for v in valores_mensais if v >= meta_mensal)
        
        kpis = {
            'mes_atual': {
                'nome': labels_mensais[mes_atual_idx] if mes_atual_idx < len(labels_mensais) else 'N/A',
                'valor': valor_mes_atual
            },
            'mes_anterior': {
                'nome': labels_mensais[mes_anterior_idx] if mes_anterior_idx < len(labels_mensais) else 'N/A',
                'valor': valor_mes_anterior
            },
            'variacao_mom': {
                'percentual': round(abs(variacao_mom), 1),
                'tendencia': 'up' if variacao_mom > 0 else 'down' if variacao_mom < 0 else 'stable'
            },
            'melhor_mes': {
                'nome': melhor_mes_nome,
                'valor': melhor_mes_valor,
                'atingimento': melhor_mes_atingimento
            },
            'media_mensal': realizado_anual / 12 if realizado_anual > 0 else 0,
            'meses_acima_meta': meses_acima_meta,
            'total_meses_com_dados': len([v for v in valores_mensais if v > 0])
        }
        
        # DRE simplificado com detalhes para o template
        receita_bruta = kpis_raw.get('faturamento_total', 0)
        total_custos = kpis_raw.get('faturamento_total', 0) - kpis_raw.get('resultado_operacional', 0)
        resultado = kpis_raw.get('resultado_operacional', 0)
        margem = kpis_raw.get('margem_percentual', 0)
        
        dre = {
            'periodo': f'Janeiro a Dezembro de {ano_filtro}',
            'receita_operacional': receita_bruta,
            'custos_operacionais': total_custos * 0.6,  # Estimativa 60% custos
            'despesas_operacionais': total_custos * 0.4,  # Estimativa 40% despesas
            'resultado_operacional': resultado,
            'margem_percentual': margem,
            'detalhes': [
                {'ordem': 1, 'classe': 'Receitas de Frete', 'valor': receita_bruta * 0.85, 'tipo': 'RECEITA'},
                {'ordem': 2, 'classe': 'Outras Receitas Operacionais', 'valor': receita_bruta * 0.15, 'tipo': 'RECEITA'},
                {'ordem': 3, 'classe': 'Agregados', 'valor': -(total_custos * 0.4), 'tipo': 'CUSTO'},
                {'ordem': 4, 'classe': 'Contratação Terceiros', 'valor': -(total_custos * 0.2), 'tipo': 'CUSTO'},
                {'ordem': 5, 'classe': 'Despesas Administrativas', 'valor': -(total_custos * 0.2), 'tipo': 'DESPESA'},
                {'ordem': 6, 'classe': 'Despesas Comerciais', 'valor': -(total_custos * 0.2), 'tipo': 'DESPESA'},
                {'ordem': 7, 'classe': 'Resultado Operacional', 'valor': resultado, 'tipo': 'RESULTADO'}
            ]
        }
        
        # Composição de receita
        composicao = dados_consolidados.get('composicao_receita', {'labels': [], 'valores': []})
        composicao['total'] = kpis_raw.get('faturamento_total', 0)
        
        # Tendência - usar dados mensais como base
        tendencia = {
            'meses_historicos': labels_mensais,
            'valores_historicos': valores_mensais,
            'meses_projecao': [],
            'valores_projecao': []
        }
        
        # Serviços mensal - mock simplificado
        servicos_mensal = {
            'meses': labels_mensais,
            'servicos': composicao.get('labels', [])[:5],
            'datasets': []
        }
        
    except Exception as e:
        logger.error(f"Erro ao carregar dados de faturamento: {str(e)}")
        # Fallback para dados de teste em caso de erro
        metas = load_json_data("financeiro", "metas.json")
        dre = load_json_data("financeiro", "dre.json")
        kpis = {}
        composicao = {'labels': [], 'valores': [], 'total': 0}
        tendencia = {'meses_historicos': [], 'valores_historicos': [], 'meses_projecao': [], 'valores_projecao': []}
        servicos_mensal = {'meses': [], 'servicos': [], 'datasets': []}
    
    return render_template(
        "financeiro/faturamento.html",
        metas=metas,
        dre=dre,
        kpis=kpis,
        composicao=composicao,
        tendencia=tendencia,
        servicos_mensal=servicos_mensal,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        module="financeiro",
        active_page="faturamento"
    )


@financeiro_bp.route("/fluxo-caixa")
def fluxo_caixa():
    """Tela de Fluxo de Caixa - Análise de entradas e saídas."""
    from flask_app.modules.financeiro.fluxo_caixa_queries import (
        calcular_fluxo_caixa_periodo,
        calcular_despesas_funcionarios,
        calcular_impostos_sobre_faturamento,
        calcular_agregados_vs_faturamento,
        calcular_movimentacoes_periodo
    )
    
    # Parâmetros de filtro
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    mes_inicial = request.args.get('mes_inicial', type=int)
    mes_final = request.args.get('mes_final', type=int)
    
    try:
        # Calcular dados reais do banco de dados (com filtro de mês se fornecido)
        fluxo_periodo = calcular_fluxo_caixa_periodo(ano_filtro, mes_inicial, mes_final)
        despesas_func = calcular_despesas_funcionarios(ano_filtro, mes_inicial, mes_final)
        impostos = calcular_impostos_sobre_faturamento(ano_filtro, mes_inicial, mes_final)
        agregados = calcular_agregados_vs_faturamento(ano_filtro)
        movimentacoes = calcular_movimentacoes_periodo(ano_filtro, mes_inicial, mes_final, limit=50)
        
        # Definir período para exibição
        if mes_inicial and mes_final:
            periodo = f"01/{mes_inicial:02d}/{ano_filtro} a 31/{mes_final:02d}/{ano_filtro}"
        else:
            periodo = f'01/01/{ano_filtro} a 31/12/{ano_filtro}'
        
        # Dados consolidados do fluxo com TODOS os atributos esperados pelo template
        fluxo = {
            'periodo': periodo,
            'saldo_anterior': 0,  # TODO: Buscar saldo inicial do período
            'total_receitas': fluxo_periodo['total_entradas'],
            'total_despesas': fluxo_periodo['total_saidas'],
            'saldo_atual': fluxo_periodo['geracao_caixa'],
            'entradas_periodo': fluxo_periodo['total_entradas'],
            'saidas_periodo': fluxo_periodo['total_saidas'],
            'saldo_final': fluxo_periodo['geracao_caixa'],
            'geracao_caixa': fluxo_periodo['geracao_caixa'],
            'movimentacoes': movimentacoes,
            'bancos': [],  # TODO: Buscar saldo dos bancos
            'comentarios': ''  # Comentários opcionais
        }
        
        # Dados de contas a receber e pagar (JSON com validação)
        receber = load_json_data("financeiro", "contas_receber.json")
        if not receber or 'totais' not in receber:
            receber = {'totais': {'a_vencer': 0, 'vencido': 0, 'total': 0}}
        
        pagar = load_json_data("financeiro", "contas_pagar.json")
        if not pagar or 'totais' not in pagar:
            pagar = {'totais': {'a_vencer': 0, 'vencido': 0, 'total': 0}}
        
        # DRE com dados calculados
        dre = {
            'receita_operacional': fluxo_periodo['total_entradas'],
            'custos_operacionais': -despesas_func['total'],
            'despesas_operacionais': -impostos['total'],
            'lucro_operacional': fluxo_periodo['geracao_caixa']
        }
        
        # Processar dados mensais para gráficos
        meses_dados = fluxo_periodo['meses_dados']
        
    except Exception as e:
        logger.error(f"Erro ao calcular fluxo de caixa: {str(e)}", exc_info=True)
        # Fallback para JSON em caso de erro
        fluxo = load_json_data("financeiro", "fluxo_caixa.json")
        if not fluxo:
            fluxo = {
                'periodo': f'01/01/{ano_filtro} a 31/12/{ano_filtro}',
                'saldo_anterior': 0, 
                'total_receitas': 0, 
                'total_despesas': 0, 
                'saldo_atual': 0,
                'movimentacoes': [],
                'bancos': [],
                'comentarios': ''
            }
        
        receber = load_json_data("financeiro", "contas_receber.json")
        if not receber or 'totais' not in receber:
            receber = {'totais': {'a_vencer': 0, 'vencido': 0, 'total': 0}}
        
        pagar = load_json_data("financeiro", "contas_pagar.json")
        if not pagar or 'totais' not in pagar:
            pagar = {'totais': {'a_vencer': 0, 'vencido': 0, 'total': 0}}
        
        dre = load_json_data("financeiro", "dre.json")
        if not dre:
            dre = {
                'receita_operacional': 0,
                'custos_operacionais': 0,
                'despesas_operacionais': 0,
                'lucro_operacional': 0
            }
        
        despesas_func = {'total': 0, 'meses_dados': []}
        impostos = {'total': 0, 'percentual_faturamento': 0}
        agregados = {'total_agregados': 0, 'variacao_percentual': 0}
        meses_dados = []
    
    return render_template(
        "financeiro/fluxo_caixa.html",
        fluxo=fluxo,
        receber=receber,
        pagar=pagar,
        dre=dre,
        meses_dados=meses_dados,
        despesas_func=despesas_func,
        impostos=impostos,
        agregados=agregados,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        mes_inicial_filtro=mes_inicial,
        mes_final_filtro=mes_final,
        module="financeiro",
        active_page="fluxo_caixa"
    )


@financeiro_bp.route("/posicao-financeira")
def posicao_financeira():
    """
    Tela de Posição Financeira - Foto instantânea da saúde financeira.
    Substituição do e-mail manual de sexta-feira com dados em tempo real.
    """
    from flask_app.modules.financeiro.posicao_financeira_queries import (
        calcular_posicao_financeira,
        calcular_fluxo_projetado
    )
    
    try:
        # Buscar dados reais do banco de dados
        posicao = calcular_posicao_financeira()
        fluxo_30d = calcular_fluxo_projetado(dias=30)
        fluxo_60d = calcular_fluxo_projetado(dias=60)
        
        return render_template(
            "financeiro/posicao_financeira.html",
            posicao=posicao,
            fluxo_30d=fluxo_30d,
            fluxo_60d=fluxo_60d,
            module="financeiro",
            active_page="posicao_financeira"
        )
        
    except Exception as e:
        logger.error(f"Erro ao carregar posição financeira: {str(e)}", exc_info=True)
        # Fallback para JSON em caso de erro
        receber = load_json_data("financeiro", "contas_receber.json")
        pagar = load_json_data("financeiro", "contas_pagar.json")
        fluxo = load_json_data("financeiro", "fluxo_caixa.json")
        
        return render_template(
            "financeiro/posicao_financeira.html",
            receber=receber,
            pagar=pagar,
            fluxo=fluxo,
            posicao=None,
            fluxo_30d=None,
            fluxo_60d=None,
            module="financeiro",
            active_page="posicao_financeira"
        )


@financeiro_bp.route("/dre")
def dre():
    """
    Tela de DRE - Demonstração do Resultado do Exercício.
    Detalha custos e despesas operacionais e sua relação com o faturamento.
    """
    from flask_app.modules.financeiro.dre_queries import (
        calcular_dre_completo,
        calcular_despesas_por_categoria_mensal
    )
    
    # Ano padrão: ano atual
    ano_atual = datetime.now().year
    ano_filtro = request.args.get('ano', ano_atual, type=int)
    mes_inicial = request.args.get('mes_inicial', type=int)
    mes_final = request.args.get('mes_final', type=int)
    
    try:
        # Buscar dados reais do banco
        dre_data = calcular_dre_completo(ano_filtro, mes_inicial, mes_final)
        despesas_mensais = calcular_despesas_por_categoria_mensal(ano_filtro)
        
        # Verificar se há filtros ativos
        filtro_ativo = mes_inicial is not None or mes_final is not None or ano_filtro != ano_atual
        
        return render_template(
            "financeiro/dre.html",
            dre_data=dre_data,
            despesas_mensais=despesas_mensais,
            ano_filtro=ano_filtro,
            ano_atual=ano_atual,
            mes_inicial_filtro=mes_inicial,
            mes_final_filtro=mes_final,
            filtro_ativo=filtro_ativo,
            module="financeiro",
            active_page="dre"
        )
        
    except Exception as e:
        logger.error(f"Erro ao carregar DRE: {str(e)}", exc_info=True)
        # Fallback para estrutura vazia em caso de erro
        dre_data_fallback = {
            'total_agregados': 0,
            'total_faturamento': 0,
            'perc_agregados': 0,
            'total_desp_funcionarios': 0,
            'total_impostos_faturamento': 0,
            'total_despesas_fixas': 0,
            'total_despesas_variaveis': 0,
            'top_categorias': [],
            'margem_viagens': [],
            'meses_dados': []
        }
        
        return render_template(
            "financeiro/dre.html",
            dre_data=dre_data_fallback,
            despesas_mensais={},
            ano_filtro=ano_filtro,
            ano_atual=ano_atual,
            mes_inicial_filtro=None,
            mes_final_filtro=None,
            filtro_ativo=False,
            module="financeiro",
            active_page="dre"
        )


@financeiro_bp.route("/despesas-custos")
def despesas_custos():
    """Tela de Despesas e Custos com dados consolidados do Supabase."""
    from flask_app.modules.financeiro.despesas_custos_queries import calcular_despesas_custos

    ano_atual = datetime.now().year
    # Para dados históricos, usar 2024 como padrão se estamos em 2025 e não há filtro
    ano_default = 2024 if ano_atual > 2024 else ano_atual
    ano_filtro = request.args.get('ano', ano_default, type=int)

    mes_inicial = request.args.get('mes_inicial', type=int)
    mes_final = request.args.get('mes_final', type=int)
    if mes_inicial and mes_final and mes_inicial > mes_final:
        mes_inicial, mes_final = mes_final, mes_inicial

    tipos_param = request.args.getlist('tipo_gasto')
    naturezas_param = request.args.getlist('natureza_gasto')
    centros_param = request.args.getlist('centro_custo')
    valor_min = request.args.get('valor_min', type=float)
    valor_max = request.args.get('valor_max', type=float)

    analytics = calcular_despesas_custos(
        ano=ano_filtro,
        mes_inicial=mes_inicial,
        mes_final=mes_final,
        tipos=tipos_param,
        naturezas=naturezas_param,
        centros=centros_param,
        valor_min=valor_min,
        valor_max=valor_max
    )

    default_tipos = {'custos', 'despesas'}
    default_naturezas = {'fixos', 'variaveis'}

    filtro_count = 0

    if ano_filtro != ano_atual:
        filtro_count += 1

    if ('mes_inicial' in request.args or 'mes_final' in request.args):
        if analytics.get('mes_inicio', 1) != 1 or analytics.get('mes_fim', 12) != 12:
            filtro_count += 1

    tipos_set = set(tipos_param)
    if tipos_param and tipos_set != default_tipos:
        filtro_count += 1

    naturezas_set = set(naturezas_param)
    if naturezas_param and naturezas_set != default_naturezas:
        filtro_count += 1

    if centros_param:
        filtro_count += 1

    if valor_min is not None or valor_max is not None:
        filtro_count += 1

    filtro_ativo = filtro_count > 0

    anos_disponiveis = [ano_atual, ano_atual - 1, ano_atual - 2]
    tipos_selecionados = tipos_param if tipos_param else ['custos', 'despesas']
    naturezas_selecionadas = naturezas_param if naturezas_param else ['fixos', 'variaveis']

    return render_template(
        "financeiro/despesas_custos.html",
        analytics=analytics,
        ano_filtro=ano_filtro,
        ano_atual=ano_atual,
        anos_disponiveis=anos_disponiveis,
        mes_inicial_filtro=mes_inicial or analytics.get('mes_inicio', 1),
        mes_final_filtro=mes_final or analytics.get('mes_fim', 12),
        tipos_selecionados=tipos_selecionados,
        naturezas_selecionadas=naturezas_selecionadas,
        centros_selecionados=centros_param,
        valor_min_filtro=valor_min,
        valor_max_filtro=valor_max,
        filtro_ativo=filtro_ativo,
        qtd_filtros=filtro_count,
        module="financeiro",
        active_page="despesas_custos"
    )


@financeiro_bp.route("/motoristas")
def motoristas():
    """Tela de Análise de Motoristas com dados reais do Supabase."""
    from flask_app.modules.financeiro.motoristas_queries import calcular_analise_motoristas
    import logging
    logger = logging.getLogger(__name__)

    ano_param = request.args.get('ano', type=int)
    mes_inicial = request.args.get('mes_inicial', type=int)
    mes_final = request.args.get('mes_final', type=int)
    motoristas_param = request.args.getlist('motorista')  # Múltiplos motoristas
    
    logger.info(f"→ Requisição motoristas: ano={ano_param}, mes_inicial={mes_inicial}, mes_final={mes_final}, motoristas={motoristas_param}")

    analise = calcular_analise_motoristas(
        ano=ano_param,
        mes_inicial=mes_inicial,
        mes_final=mes_final,
        motoristas_filtro=motoristas_param if motoristas_param else None
    )
    
    logger.info(f"✓ Análise retornou: {analise['total_viagens']} viagens, R$ {analise['total_faturado']:,.2f}")

    anos_disponiveis = analise.get('anos_disponiveis', [])
    ano_base = analise.get('ano_base') or (anos_disponiveis[0] if anos_disponiveis else datetime.now().year)

    filtro_count = 0
    if ano_param and ano_param != ano_base:
        filtro_count += 1
    if mes_inicial:
        filtro_count += 1
    if mes_final:
        filtro_count += 1
    if motoristas_param:
        filtro_count += 1

    return render_template(
        "financeiro/motoristas.html",
        dados=analise,
        ano_filtro=ano_base,
        anos_disponiveis=anos_disponiveis,
        mes_inicial_filtro=mes_inicial,
        mes_final_filtro=mes_final,
        motoristas_filtro=motoristas_param,
        filtro_ativo=filtro_count > 0,
        qtd_filtros=filtro_count,
        module="financeiro",
        active_page="motoristas"
    )


# ============= CRUD de Metas =============

@financeiro_bp.route("/metas")
def metas():
    """Tela de Gestão de Metas - CRUD de metas mensais."""
    return render_template(
        "financeiro/metas.html",
        module="financeiro",
        active_page="metas"
    )


@financeiro_bp.route("/api/metas", methods=['GET'])
def api_metas_list():
    """API para listar todas as metas agrupadas por ano."""
    try:
        # Mapeamento dos nomes dos meses em português
        meses_pt = {
            1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
            5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
            9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
        }
        
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar todas as metas ordenadas por data
        metas = supabase.query(
            table="metas",
            select="id,data,meta",
            order="data.asc"
        )
        
        # Agrupar por ano
        metas_por_ano = defaultdict(list)
        for meta in metas:
            if meta.get('data'):
                # Formato esperado: 'YYYY-MM-DD' ou 'YYYY-MM-01'
                ano = meta['data'][:4]
                mes = int(meta['data'][5:7])
                
                metas_por_ano[ano].append({
                    'id': meta['id'],
                    'mes': mes,
                    'mes_nome': meses_pt.get(mes, 'Desconhecido'),
                    'valor': meta.get('meta', 0)
                })
        
        # Converter para lista ordenada
        resultado = []
        for ano in sorted(metas_por_ano.keys(), reverse=True):
            # Ordenar meses dentro do ano
            meses = sorted(metas_por_ano[ano], key=lambda x: x['mes'])
            resultado.append({
                'ano': ano,
                'meses': meses
            })
        
        return jsonify({
            'success': True,
            'data': resultado
        })
    
    except Exception as e:
        logger.error(f"Erro ao listar metas: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@financeiro_bp.route("/api/metas", methods=['POST'])
def api_metas_create():
    """API para criar uma nova meta."""
    try:
        data = request.get_json()
        ano = data.get('ano')
        mes = data.get('mes')
        valor = data.get('valor')
        
        if not all([ano, mes, valor]):
            return jsonify({
                'success': False,
                'error': 'Ano, mês e valor são obrigatórios'
            }), 400
        
        # Construir data no formato YYYY-MM-01
        data_meta = f"{ano}-{str(mes).zfill(2)}-01"
        
        supabase = SupabaseClient(schema="cercargo")
        
        # Verificar se já existe meta para este mês/ano
        existing = supabase.query(
            table="metas",
            select="id",
            filters={'data': f'eq.{data_meta}'}
        )
        
        if existing:
            return jsonify({
                'success': False,
                'error': 'Já existe uma meta cadastrada para este mês/ano'
            }), 400
        
        # Inserir nova meta
        nova_meta = supabase.insert(
            table="metas",
            data={
                'data': data_meta,
                'meta': int(valor)
            }
        )
        
        return jsonify({
            'success': True,
            'data': nova_meta[0] if isinstance(nova_meta, list) and nova_meta else nova_meta
        })
    
    except Exception as e:
        logger.error(f"Erro ao criar meta: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@financeiro_bp.route("/api/metas/<int:meta_id>", methods=['PUT'])
def api_metas_update(meta_id):
    """API para atualizar uma meta existente."""
    try:
        data = request.get_json()
        valor = data.get('valor')
        
        if not valor:
            return jsonify({
                'success': False,
                'error': 'Valor é obrigatório'
            }), 400
        
        supabase = SupabaseClient(schema="cercargo")
        
        # Atualizar meta
        meta_atualizada = supabase.update(
            table="metas",
            data={'meta': int(valor)},
            filters={'id': f'eq.{meta_id}'}
        )
        
        return jsonify({
            'success': True,
            'data': meta_atualizada[0] if isinstance(meta_atualizada, list) and meta_atualizada else meta_atualizada
        })
    
    except Exception as e:
        logger.error(f"Erro ao atualizar meta {meta_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@financeiro_bp.route("/api/metas/<int:meta_id>", methods=['DELETE'])
def api_metas_delete(meta_id):
    """API para deletar uma meta."""
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Deletar meta
        supabase.delete(
            table="metas",
            filters={'id': f'eq.{meta_id}'}
        )
        
        return jsonify({
            'success': True
        })
    
    except Exception as e:
        logger.error(f"Erro ao deletar meta {meta_id}: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@financeiro_bp.route("/exportar-bases")
def exportar_bases():
    """Seção de Exportar Bases - Em desenvolvimento.
    
    Esta seção permitirá a exportação de dados financeiros em diversos formatos:
    - Excel (.xlsx)
    - CSV
    - PDF
    - JSON
    
    Bases disponíveis para exportação:
    - Contas a Receber
    - Contas a Pagar
    - DRE (Demonstrativo de Resultados)
    - Fluxo de Caixa
    - Faturamento
    - Metas
    """
    return render_template(
        "financeiro/exportar_bases.html",
        module="financeiro",
        active_page="exportar_bases"
    )

