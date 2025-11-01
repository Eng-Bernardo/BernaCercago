"""
Helpers para consultas financeiras no Supabase.
Funções auxiliares para processar dados de faturamento, metas e DRE.
"""

from flask_app.utils.supabase_client import SupabaseClient
from datetime import datetime
from collections import defaultdict
from typing import Dict, List, Any
import logging

logger = logging.getLogger(__name__)

# Mapeamento dos nomes dos meses em português
MESES_PT = {
    1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
    5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
    9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
}


def buscar_metas_ano(ano: int) -> Dict[str, Any]:
    """
    Busca as metas do ano e agrupa por mês.
    
    Args:
        ano: Ano para filtrar as metas
        
    Returns:
        Dict com metas organizadas por mês e totais anuais
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar metas do ano
        metas_raw = supabase.query(
            table="metas",
            select="id,data,meta",
            filters={'data': f'gte.{ano}-01-01', 'data': f'lte.{ano}-12-31'},
            order="data.asc"
        )
        
        # Organizar por mês
        metas_por_mes = {}
        for meta in metas_raw:
            if meta.get('data'):
                mes = int(meta['data'][5:7])
                if mes not in metas_por_mes:
                    metas_por_mes[mes] = {
                        'mes': mes,
                        'mes_nome': MESES_PT[mes],
                        'meta': 0
                    }
                # Se houver múltiplas metas para o mesmo mês, pegar a mais recente
                metas_por_mes[mes]['meta'] = meta.get('meta', 0)
        
        # Calcular meta anual
        meta_anual = sum(m['meta'] for m in metas_por_mes.values())
        
        return {
            'ano': ano,
            'metas_por_mes': metas_por_mes,
            'meta_anual': meta_anual
        }
        
    except Exception as e:
        logger.error(f"Erro ao buscar metas do ano {ano}: {str(e)}")
        return {
            'ano': ano,
            'metas_por_mes': {},
            'meta_anual': 0
        }


def calcular_receitas_realizadas_ano(ano: int) -> Dict[str, Any]:
    """
    Calcula as receitas realizadas por mês do ano.
    Usa a VIEW vw_container_bi_consolidado que já inclui fretes da Ponteira.
    IMPORTANTE: Filtra pelo ANO extraído da data (não por range) para evitar dados duplicados
    
    Args:
        ano: Ano para calcular receitas
        
    Returns:
        Dict com receitas organizadas por mês e total anual
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar da VIEW consolidada que já inclui fretes ponteira
        containers = supabase.query(
            table="vw_container_bi_consolidado",
            select="emissao,vlrtotal,desctpservico",
            filters={}
        )
        
        # Agrupar por mês, filtrando pelo ano correto
        receitas_por_mes = defaultdict(float)
        for container in containers:
            emissao = container.get('emissao')
            if not emissao:
                continue
            
            # Extrair ano da data de emissão
            ano_emissao = int(emissao[:4])
            if ano_emissao != ano:
                continue
            
            # Pular registros de ANULAÇÃO CTE
            desc_servico = container.get('desctpservico', '')
            if desc_servico == 'ANULAÇÃO CTE':
                continue
                
            if container.get('vlrtotal'):
                mes = int(emissao[5:7])
                receitas_por_mes[mes] += float(container['vlrtotal'])
        
        # Organizar resultado
        receitas_mes = {}
        for mes in range(1, 13):
            receitas_mes[mes] = {
                'mes': mes,
                'mes_nome': MESES_PT[mes],
                'realizado': receitas_por_mes.get(mes, 0)
            }
        
        # Calcular total anual
        realizado_anual = sum(receitas_por_mes.values())
        
        return {
            'ano': ano,
            'receitas_por_mes': receitas_mes,
            'realizado_anual': realizado_anual
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular receitas do ano {ano}: {str(e)}")
        return {
            'ano': ano,
            'receitas_por_mes': {},
            'realizado_anual': 0
        }


def consolidar_dados_faturamento(ano: int) -> Dict[str, Any]:
    """
    Consolida dados de metas e receitas realizadas para a tela de faturamento.
    
    Args:
        ano: Ano para análise
        
    Returns:
        Dict com dados consolidados para exibição
    """
    try:
        # Buscar metas
        dados_metas = buscar_metas_ano(ano)
        
        # Buscar receitas realizadas
        dados_receitas = calcular_receitas_realizadas_ano(ano)
        
        # Consolidar meses
        meses = []
        for mes in range(1, 13):
            meta_mes = dados_metas['metas_por_mes'].get(mes, {})
            receita_mes = dados_receitas['receitas_por_mes'].get(mes, {})
            
            meta_valor = meta_mes.get('meta', 0)
            realizado_valor = receita_mes.get('realizado', 0)
            
            # Calcular percentual
            percentual = (realizado_valor / meta_valor * 100) if meta_valor > 0 else 0
            
            meses.append({
                'mes': MESES_PT[mes],
                'mes_numero': mes,
                'meta': meta_valor,
                'realizado': realizado_valor,
                'diferenca': realizado_valor - meta_valor,
                'percentual': percentual
            })
        
        # Calcular totais e percentual anual
        meta_anual = dados_metas['meta_anual']
        realizado_anual = dados_receitas['realizado_anual']
        percentual_atingimento = (realizado_anual / meta_anual * 100) if meta_anual > 0 else 0
        
        return {
            'ano': ano,
            'meses': meses,
            'meta_anual': meta_anual,
            'realizado_anual': realizado_anual,
            'percentual_atingimento': round(percentual_atingimento, 1)
        }
        
    except Exception as e:
        logger.error(f"Erro ao consolidar dados de faturamento: {str(e)}")
        return {
            'ano': ano,
            'meses': [],
            'meta_anual': 0,
            'realizado_anual': 0,
            'percentual_atingimento': 0
        }


def calcular_dre_periodo(ano: int, mes: int = None) -> Dict[str, Any]:
    """
    Calcula o DRE para um período (ano ou mês específico).
    
    Args:
        ano: Ano para análise
        mes: Mês específico (opcional, se None calcula o ano todo)
        
    Returns:
        Dict com dados do DRE
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Construir filtros de data
        if mes:
            data_inicio = f"{ano}-{str(mes).zfill(2)}-01"
            # Último dia do mês
            if mes == 12:
                data_fim = f"{ano}-12-31"
            else:
                data_fim = f"{ano}-{str(mes+1).zfill(2)}-01"
            periodo = f"{MESES_PT[mes]}/{ano}"
        else:
            data_inicio = f"{ano}-01-01"
            data_fim = f"{ano}-12-31"
            periodo = str(ano)
        
        # Buscar lançamentos do DRE
        lancamentos = supabase.query(
            table="dre",
            select="classe,grupo,tipo,valorpago",
            filters={
                'datapago': f'gte.{data_inicio}',
                'datapago': f'lt.{data_fim}'
            }
        )
        
        # Categorizar receitas, custos e despesas
        receitas = 0
        custos = 0
        despesas = 0
        detalhes = []
        
        for lanc in lancamentos:
            valor = float(lanc.get('valorpago', 0))
            tipo = lanc.get('tipo', 0)
            classe = lanc.get('classe', '')
            grupo = lanc.get('grupo', '')
            
            # Tipo 1 = Receita, Tipo 2 = Despesa/Custo
            if tipo == 1:
                receitas += valor
                detalhes.append({
                    'tipo': 'RECEITA',
                    'descricao': f"{classe} - {grupo}",
                    'valor': valor
                })
            elif tipo == 2:
                # Separar custos de despesas (pode ser refinado conforme necessidade)
                if 'CUSTO' in classe.upper() or 'CMV' in classe.upper():
                    custos += abs(valor)
                    detalhes.append({
                        'tipo': 'CUSTO',
                        'descricao': f"{classe} - {grupo}",
                        'valor': valor
                    })
                else:
                    despesas += abs(valor)
                    detalhes.append({
                        'tipo': 'DESPESA',
                        'descricao': f"{classe} - {grupo}",
                        'valor': valor
                    })
        
        # Calcular resultado e margem
        resultado_operacional = receitas - custos - despesas
        margem_percentual = (resultado_operacional / receitas * 100) if receitas > 0 else 0
        
        return {
            'periodo': periodo,
            'receita_operacional': receitas,
            'custos_operacionais': custos,
            'despesas_operacionais': despesas,
            'resultado_operacional': resultado_operacional,
            'margem_percentual': round(margem_percentual, 1),
            'detalhes': detalhes
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular DRE: {str(e)}")
        return {
            'periodo': periodo if 'periodo' in locals() else f"{ano}",
            'receita_operacional': 0,
            'custos_operacionais': 0,
            'despesas_operacionais': 0,
            'resultado_operacional': 0,
            'margem_percentual': 0,
            'detalhes': []
        }


def calcular_metricas_kpi(ano: int) -> Dict[str, Any]:
    """
    Calcula métricas de KPI para os cards do dashboard de faturamento.
    
    Returns:
        Dict com métricas: mês atual vs anterior, melhor mês, média mensal, etc.
    """
    try:
        from datetime import datetime
        
        # Buscar dados consolidados do ano
        dados_faturamento = consolidar_dados_faturamento(ano)
        meses_data = dados_faturamento['meses']
        
        # Mês atual (último mês com dados)
        mes_atual = datetime.now().month
        ano_atual = datetime.now().year
        
        # Se não for o ano atual, pegar dezembro
        if ano != ano_atual:
            mes_atual = 12
        
        # Encontrar último mês com faturamento
        ultimo_mes_com_dados = None
        for mes_data in reversed(meses_data):
            if mes_data['realizado'] > 0:
                ultimo_mes_com_dados = mes_data
                break
        
        # Mês anterior ao último com dados
        mes_anterior = None
        if ultimo_mes_com_dados:
            mes_num = ultimo_mes_com_dados['mes_numero']
            for mes_data in meses_data:
                if mes_data['mes_numero'] == mes_num - 1 and mes_data['realizado'] > 0:
                    mes_anterior = mes_data
                    break
        
        # Calcular variação MoM (Month over Month)
        if ultimo_mes_com_dados and mes_anterior:
            valor_atual = ultimo_mes_com_dados['realizado']
            valor_anterior = mes_anterior['realizado']
            variacao_mom = ((valor_atual - valor_anterior) / valor_anterior * 100) if valor_anterior > 0 else 0
            variacao_valor = valor_atual - valor_anterior
        else:
            valor_atual = ultimo_mes_com_dados['realizado'] if ultimo_mes_com_dados else 0
            valor_anterior = 0
            variacao_mom = 0
            variacao_valor = 0
        
        # Encontrar melhor mês
        melhor_mes = max(meses_data, key=lambda x: x['realizado']) if meses_data else None
        
        # Calcular média mensal (apenas meses com dados)
        meses_com_dados = [m for m in meses_data if m['realizado'] > 0]
        media_mensal = sum(m['realizado'] for m in meses_com_dados) / len(meses_com_dados) if meses_com_dados else 0
        
        # Atingimento médio
        atingimento_medio = sum(m['percentual'] for m in meses_com_dados) / len(meses_com_dados) if meses_com_dados else 0
        
        return {
            'mes_atual': {
                'nome': ultimo_mes_com_dados['mes'] if ultimo_mes_com_dados else 'N/A',
                'valor': valor_atual,
                'meta': ultimo_mes_com_dados['meta'] if ultimo_mes_com_dados else 0,
                'atingimento': ultimo_mes_com_dados['percentual'] if ultimo_mes_com_dados else 0
            },
            'mes_anterior': {
                'nome': mes_anterior['mes'] if mes_anterior else 'N/A',
                'valor': valor_anterior
            },
            'variacao_mom': {
                'percentual': round(variacao_mom, 1),
                'valor': variacao_valor,
                'tendencia': 'up' if variacao_mom > 0 else 'down' if variacao_mom < 0 else 'stable'
            },
            'melhor_mes': {
                'nome': melhor_mes['mes'] if melhor_mes else 'N/A',
                'valor': melhor_mes['realizado'] if melhor_mes else 0,
                'atingimento': melhor_mes['percentual'] if melhor_mes else 0
            },
            'media_mensal': round(media_mensal, 2),
            'atingimento_medio': round(atingimento_medio, 1),
            'meses_acima_meta': len([m for m in meses_com_dados if m['percentual'] >= 100]),
            'total_meses_com_dados': len(meses_com_dados)
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular métricas KPI: {str(e)}")
        return {
            'mes_atual': {'nome': 'N/A', 'valor': 0, 'meta': 0, 'atingimento': 0},
            'mes_anterior': {'nome': 'N/A', 'valor': 0},
            'variacao_mom': {'percentual': 0, 'valor': 0, 'tendencia': 'stable'},
            'melhor_mes': {'nome': 'N/A', 'valor': 0, 'atingimento': 0},
            'media_mensal': 0,
            'atingimento_medio': 0,
            'meses_acima_meta': 0,
            'total_meses_com_dados': 0
        }


def calcular_composicao_receita(ano: int) -> Dict[str, Any]:
    """
    Calcula a composição da receita por tipo de serviço.
    Usa a coluna desctpservico da view vw_container_bi_consolidado.
    
    Returns:
        Dict com tipos de serviço e valores
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar da VIEW consolidada
        containers = supabase.query(
            table="vw_container_bi_consolidado",
            select="emissao,vlrtotal,desctpservico",
            filters={}
        )
        
        # Agrupar por tipo de serviço para o ano específico
        composicao = defaultdict(float)
        for container in containers:
            emissao = container.get('emissao')
            if not emissao:
                continue
            
            # Filtrar pelo ano
            ano_emissao = int(emissao[:4])
            if ano_emissao != ano:
                continue
            
            # Pular ANULAÇÃO CTE
            desc_servico = container.get('desctpservico', 'Outros')
            if desc_servico == 'ANULAÇÃO CTE':
                continue
            
            if container.get('vlrtotal'):
                composicao[desc_servico] += float(container['vlrtotal'])
        
        # Ordenar por valor
        composicao_ordenada = sorted(composicao.items(), key=lambda x: x[1], reverse=True)
        
        return {
            'labels': [item[0] for item in composicao_ordenada],
            'valores': [item[1] for item in composicao_ordenada],
            'total': sum(composicao.values())
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular composição de receita: {str(e)}")
        return {
            'labels': [],
            'valores': [],
            'total': 0
        }


def calcular_tendencia_crescimento(ano: int, meses_projecao: int = 6) -> Dict[str, Any]:
    """
    Calcula tendência de crescimento com regressão linear e projeta meses futuros.
    
    Args:
        ano: Ano para análise
        meses_projecao: Quantos meses projetar para frente
        
    Returns:
        Dict com dados históricos e projeção
    """
    try:
        from datetime import datetime
        
        # Buscar dados consolidados
        dados_faturamento = consolidar_dados_faturamento(ano)
        meses_data = dados_faturamento['meses']
        
        # Filtrar apenas meses com dados reais (valor > 0)
        meses_com_dados = [(m['mes_numero'], m['realizado']) for m in meses_data if m['realizado'] > 0]
        
        if len(meses_com_dados) < 2:
            return {
                'meses_historicos': [],
                'valores_historicos': [],
                'meses_projecao': [],
                'valores_projecao': []
            }
        
        # Preparar dados para regressão linear
        X = [m[0] for m in meses_com_dados]  # Meses (1-12)
        y = [m[1] for m in meses_com_dados]  # Valores
        
        # Calcular regressão linear simples: y = a + bx
        n = len(X)
        sum_x = sum(X)
        sum_y = sum(y)
        sum_xy = sum(x * y for x, y in zip(X, y))
        sum_x2 = sum(x ** 2 for x in X)
        
        # Coeficientes da regressão
        b = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
        a = (sum_y - b * sum_x) / n
        
        # Último mês com dados
        ultimo_mes = max(X)
        
        # Gerar projeção
        meses_futuros = []
        valores_projetados = []
        
        for i in range(1, meses_projecao + 1):
            mes_futuro = ultimo_mes + i
            valor_projetado = a + b * mes_futuro
            # Garantir que não fique negativo
            valor_projetado = max(0, valor_projetado)
            
            meses_futuros.append(mes_futuro)
            valores_projetados.append(round(valor_projetado, 2))
        
        # Nomes dos meses
        meses_nomes = []
        for mes in meses_futuros:
            if mes <= 12:
                meses_nomes.append(MESES_PT[mes])
            else:
                # Meses do próximo ano
                mes_ajustado = ((mes - 1) % 12) + 1
                meses_nomes.append(f"{MESES_PT[mes_ajustado]}/{ano+1}")
        
        return {
            'meses_historicos': [MESES_PT[m] for m in X],
            'valores_historicos': [round(v, 2) for v in y],
            'meses_projecao': meses_nomes,
            'valores_projecao': valores_projetados,
            'coeficiente_angular': round(b, 2),
            'intercepto': round(a, 2)
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular tendência: {str(e)}")
        return {
            'meses_historicos': [],
            'valores_historicos': [],
            'meses_projecao': [],
            'valores_projecao': []
        }


def calcular_faturamento_mensal_por_servico(ano: int, top_n: int = 5) -> Dict[str, Any]:
    """
    Calcula o faturamento mensal por tipo de serviço (top N).
    
    Args:
        ano: Ano para análise
        top_n: Quantos tipos de serviço incluir (default: 5)
        
    Returns:
        Dict com labels (meses), datasets (um por tipo de serviço)
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar todos os dados do ano da view consolidada
        containers = supabase.query(
            table="vw_container_bi_consolidado",
            select="emissao,vlrtotal,desctpservico",
            filters={}
        )
        
        # Dicionário para armazenar: {tipo_servico: {mes: valor}}
        from collections import defaultdict
        servicos_por_mes = defaultdict(lambda: defaultdict(float))
        totais_por_servico = defaultdict(float)
        
        for container in containers:
            emissao = container.get('emissao')
            if not emissao:
                continue
            
            # Extrair ano da data de emissão
            ano_emissao = int(emissao[:4])
            if ano_emissao != ano:
                continue
            
            # Pular registros de ANULAÇÃO CTE
            desc_servico = container.get('desctpservico', 'SEM TIPO')
            if desc_servico == 'ANULAÇÃO CTE':
                continue
            
            vlrtotal = container.get('vlrtotal')
            if vlrtotal:
                mes = int(emissao[5:7])
                valor = float(vlrtotal)
                servicos_por_mes[desc_servico][mes] += valor
                totais_por_servico[desc_servico] += valor
        
        # Pegar os top N tipos de serviço por total
        top_servicos = sorted(totais_por_servico.items(), key=lambda x: x[1], reverse=True)[:top_n]
        
        if not top_servicos:
            return {
                'meses': [],
                'servicos': [],
                'datasets': []
            }
        
        # Preparar dados para o gráfico
        meses_labels = [MESES_PT[i] for i in range(1, 13)]
        
        # Cores para cada linha (tonalidades de verde)
        cores = [
            'rgba(0, 107, 63, 1)',    # Verde Cercargo
            'rgba(16, 185, 129, 1)',  # Verde Claro
            'rgba(34, 197, 94, 1)',   # Verde Success
            'rgba(249, 115, 22, 1)',  # Laranja (destaque)
            'rgba(59, 130, 246, 1)',  # Azul
            'rgba(168, 85, 247, 1)',  # Roxo
            'rgba(236, 72, 153, 1)',  # Rosa
        ]
        
        datasets = []
        for idx, (servico, total) in enumerate(top_servicos):
            # Valores mensais para este serviço
            valores_mensais = [servicos_por_mes[servico].get(mes, 0) for mes in range(1, 13)]
            
            dataset = {
                'label': servico,
                'data': [round(v, 2) for v in valores_mensais],
                'borderColor': cores[idx % len(cores)],
                'backgroundColor': cores[idx % len(cores)].replace('1)', '0.1)'),
                'total': round(total, 2)
            }
            datasets.append(dataset)
        
        return {
            'meses': meses_labels,
            'servicos': [s[0] for s in top_servicos],
            'datasets': datasets
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular faturamento mensal por serviço: {str(e)}")
        return {
            'meses': [],
            'servicos': [],
            'datasets': []
        }
