"""
Funções para cálculos e queries da tela de Fluxo de Caixa.
Baseado nas métricas do Power BI usando a procedure PRC_DRE_TOTAL_BI.
"""

from flask_app.utils.supabase_client import SupabaseClient
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

MESES_PT = {
    1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
    5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
    9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
}


def calcular_fluxo_caixa_periodo(ano: int, mes_inicial: int = None, mes_final: int = None) -> Dict[str, Any]:
    """
    Calcula entradas, saídas e geração de caixa do período.
    Baseado nas métricas do Power BI:
    - Entradas Fluxo de Caixa = SUM(VALOR_PAGO) WHERE TIPO='RECEITA' (tipo=1 ou grupo='(+)RECEBER')
    - Saídas Fluxo de Caixa = SUM(VALOR_PAGO) WHERE TIPO='Despesa' (tipo diferente de 1)
    - Geração de Caixa = Entradas - Saídas
    
    Tabela DRE (cercargo.dre):
    - tipo: 1 = RECEITA, outros = Despesa
    - grupo: '(+)RECEBER' = RECEITA
    - conta: equivalente a CLASSE
    - grupocodccdesc: equivalente a CATEGORIA
    - valorpago: valor da transação
    - datapago: data do pagamento
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial do período (opcional, None = janeiro)
        mes_final: Mês final do período (opcional, None = dezembro)
        
    Returns:
        Dict com entradas, saídas, geração de caixa e detalhes mensais
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Definir range de meses
        mes_inicio = mes_inicial if mes_inicial else 1
        mes_fim = mes_final if mes_final else 12
        
        # Buscar dados da tabela dre
        dre_data = supabase.query(
            table="dre",
            select="datapago,tipo,grupo,valorpago,grupocodccdesc,conta",
            filters={}
        )
        
        # Agrupar por mês
        entradas_por_mes = defaultdict(float)
        saidas_por_mes = defaultdict(float)
        detalhes_categorias = defaultdict(lambda: {'receita': 0, 'despesa': 0})
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
                
            # Extrair ano/mês da data
            if isinstance(data_pago, str):
                # Formato: '2022-04-13 00:00:00' ou '2022-04-13'
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
            else:
                # Se for datetime
                ano_reg = data_pago.year
                mes_reg = data_pago.month
            
            # Filtrar pelo ano
            if ano_reg != ano:
                continue
                
            # Filtrar pelo range de meses
            if mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            valor = float(registro.get('valorpago', 0))
            tipo = registro.get('tipo')  # 1 = RECEITA
            grupo = registro.get('grupo', '')
            categoria = registro.get('grupocodccdesc', 'Outros')
            
            # Classificar entradas e saídas
            # RECEITA: tipo = 1 OU grupo = '(+)RECEBER'
            if tipo == 1 or grupo == '(+)RECEBER':
                entradas_por_mes[mes_reg] += valor
                detalhes_categorias[categoria]['receita'] += valor
            else:
                # Despesa
                saidas_por_mes[mes_reg] += valor
                detalhes_categorias[categoria]['despesa'] += valor
        
        # Calcular totais
        total_entradas = sum(entradas_por_mes.values())
        total_saidas = sum(saidas_por_mes.values())
        geracao_caixa = total_entradas - total_saidas
        
        # Preparar dados mensais para gráfico (formato esperado pelo template)
        # Incluir apenas os meses dentro do range selecionado
        meses_dados = []
        for m in range(mes_inicio, mes_fim + 1):
            entradas = entradas_por_mes.get(m, 0)
            saidas = saidas_por_mes.get(m, 0)
            saldo = entradas - saidas
            
            # Calcular componentes para o gráfico de cascata
            # Receita Operacional = Entradas
            receita_op = entradas
            # Custo Variável = 60% das saídas (estimativa)
            custo_var = saidas * 0.6
            # Margem de Contribuição = Receita - Custo Variável
            margem_contrib = receita_op - custo_var
            # Despesas Fixas = 40% das saídas (estimativa)
            despesas_fixas = saidas * 0.4
            # Lucro Operacional = Margem - Despesas Fixas
            lucro_op = margem_contrib - despesas_fixas
            # Percentual de Lucro
            perc_lucro = (lucro_op / receita_op * 100) if receita_op > 0 else 0
            
            meses_dados.append({
                'mes': MESES_PT[m],
                'mes_numero': m,
                'entradas': round(entradas, 2),
                'saidas': round(saidas, 2),
                'saldo': round(saldo, 2),
                # Campos para o template de cascata
                'receita_operacional': round(receita_op, 2),
                'custo_variavel': round(custo_var, 2),
                'margem_contribuicao': round(margem_contrib, 2),
                'despesas_fixas': round(despesas_fixas, 2),
                'lucro_operacional': round(lucro_op, 2),
                'percentual_lucro': round(perc_lucro, 2)
            })
        
        # Top categorias de despesa
        categorias_despesa = sorted(
            [(cat, dados['despesa']) for cat, dados in detalhes_categorias.items() if dados['despesa'] > 0],
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        return {
            'ano': ano,
            'mes_inicial': mes_inicial,
            'mes_final': mes_final,
            'total_entradas': round(total_entradas, 2),
            'total_saidas': round(total_saidas, 2),
            'geracao_caixa': round(geracao_caixa, 2),
            'meses_dados': meses_dados,
            'top_categorias_despesa': [
                {'categoria': cat, 'valor': round(val, 2)} 
                for cat, val in categorias_despesa
            ]
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular fluxo de caixa: {str(e)}")
        return {
            'ano': ano,
            'mes_inicial': mes_inicial,
            'mes_final': mes_final,
            'total_entradas': 0,
            'total_saidas': 0,
            'geracao_caixa': 0,
            'meses_dados': [],
            'top_categorias_despesa': []
        }


def calcular_despesas_funcionarios(ano: int, mes_inicial: int = None, mes_final: int = None) -> Dict[str, Any]:
    """
    Calcula despesas com funcionários.
    Baseado na métrica: Desp. Funcionários = SUM(VALOR_PAGO) WHERE CATEGORIA='DESPESAS FUNCIONÁRIO'
    
    Tabela DRE: grupocodccdesc = CATEGORIA
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial do período (opcional)
        mes_final: Mês final do período (opcional)
        
    Returns:
        Dict com total e detalhamento mensal
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Definir range de meses
        mes_inicio = mes_inicial if mes_inicial else 1
        mes_fim = mes_final if mes_final else 12
        
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,conta,grupocodccdesc",
            filters={}
        )
        
        despesas_por_mes = defaultdict(float)
        despesas_por_classe = defaultdict(float)
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
            
            # Extrair ano/mês
            if isinstance(data_pago, str):
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month
                
            if ano_reg != ano:
                continue
            
            # Filtrar pelo range de meses
            if mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            valor = float(registro.get('valorpago', 0))
            conta = registro.get('conta', '') or ''  # CLASSE
            categoria = registro.get('grupocodccdesc', '') or ''  # CATEGORIA
            
            # Filtrar por CATEGORIA = "DESPESAS FUNCIONÁRIO"
            if categoria and ('FUNCIONÁRIO' in categoria.upper() or 'DESPESAS FUNCIONÁRIO' in categoria.upper()):
                despesas_por_mes[mes_reg] += valor
                despesas_por_classe[conta] += valor
        
        total_despesas = sum(despesas_por_mes.values())
        
        # Dados mensais (apenas os meses do range)
        meses_dados = [
            {
                'mes': MESES_PT[m],
                'valor': round(despesas_por_mes.get(m, 0), 2)
            }
            for m in range(mes_inicio, mes_fim + 1)
        ]
        
        return {
            'ano': ano,
            'total': round(total_despesas, 2),
            'media_mensal': round(total_despesas / 12, 2) if total_despesas > 0 else 0,
            'meses_dados': meses_dados,
            'por_classe': [
                {'classe': classe, 'valor': round(valor, 2)}
                for classe, valor in sorted(despesas_por_classe.items(), key=lambda x: x[1], reverse=True)
            ]
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular despesas de funcionários: {str(e)}")
        return {
            'ano': ano,
            'total': 0,
            'media_mensal': 0,
            'meses_dados': [],
            'por_classe': []
        }


def calcular_impostos_sobre_faturamento(ano: int, mes_inicial: int = None, mes_final: int = None) -> Dict[str, Any]:
    """
    Calcula impostos sobre faturamento.
    Baseado na métrica: Total Impostos = SUM(VALOR_PAGO) WHERE CATEGORIA='IMPOSTO SOBRE FATURAMENTO'
    
    Tabela DRE: grupocodccdesc = CATEGORIA
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial do período (opcional)
        mes_final: Mês final do período (opcional)
        
    Returns:
        Dict com total de impostos e detalhamento
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Definir range de meses
        mes_inicio = mes_inicial if mes_inicial else 1
        mes_fim = mes_final if mes_final else 12
        
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,grupocodccdesc,conta",
            filters={}
        )
        
        impostos_por_mes = defaultdict(float)
        impostos_por_tipo = defaultdict(float)
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
            
            # Extrair ano/mês
            if isinstance(data_pago, str):
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month
                
            if ano_reg != ano:
                continue
            
            # Filtrar pelo range de meses
            if mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            valor = float(registro.get('valorpago', 0))
            categoria = registro.get('grupocodccdesc', '') or ''  # CATEGORIA
            conta = registro.get('conta', '') or ''  # CLASSE/tipo de imposto
            
            # Filtrar por CATEGORIA = "IMPOSTO SOBRE FATURAMENTO"
            if categoria and ('IMPOSTO SOBRE FATURAMENTO' in categoria.upper() or 'IMPOSTO' in categoria.upper()):
                impostos_por_mes[mes_reg] += valor
                impostos_por_tipo[conta] += valor
        
        total_impostos = sum(impostos_por_mes.values())
        
        # Buscar faturamento para calcular % impostos/faturamento
        try:
            from flask_app.modules.financeiro.financeiro_queries import calcular_receitas_realizadas_ano
            receitas = calcular_receitas_realizadas_ano(ano)
            faturamento_total = receitas.get('realizado_anual', 0)
        except:
            faturamento_total = 0
            
        percentual_impostos = (total_impostos / faturamento_total * 100) if faturamento_total > 0 else 0
        
        # Dados mensais (apenas os meses do range)
        meses_dados = [
            {
                'mes': MESES_PT[m],
                'valor': round(impostos_por_mes.get(m, 0), 2)
            }
            for m in range(mes_inicio, mes_fim + 1)
        ]
        
        return {
            'ano': ano,
            'total': round(total_impostos, 2),
            'percentual_faturamento': round(percentual_impostos, 2),
            'media_mensal': round(total_impostos / 12, 2) if total_impostos > 0 else 0,
            'meses_dados': meses_dados,
            'por_tipo': [
                {'tipo': tipo, 'valor': round(valor, 2)}
                for tipo, valor in sorted(impostos_por_tipo.items(), key=lambda x: x[1], reverse=True)
            ]
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular impostos: {str(e)}")
        return {
            'ano': ano,
            'total': 0,
            'percentual_faturamento': 0,
            'media_mensal': 0,
            'meses_dados': [],
            'por_tipo': []
        }


def calcular_agregados_vs_faturamento(ano: int) -> Dict[str, Any]:
    """
    Calcula despesas com agregados e variação sobre faturamento de frete.
    Baseado nas métricas:
    - Total Agregados = SUM(VALOR_PAGO) WHERE CLASSE='AGREGADOS' (campo 'conta' na tabela dre)
    - VARIAÇÃO AGREGADOS SOB FATURAMENTO = Total Agregados / FAT FRETE
    
    Args:
        ano: Ano para análise
        
    Returns:
        Dict com totais e variação
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar despesas com agregados
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,conta",
            filters={}
        )
        
        agregados_por_mes = defaultdict(float)
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
            
            # Extrair ano/mês
            if isinstance(data_pago, str):
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month
                
            if ano_reg != ano:
                continue
            
            valor = float(registro.get('valorpago', 0))
            conta = registro.get('conta', '') or ''  # CLASSE
            
            # Filtrar por CLASSE = 'AGREGADOS'
            if conta and 'AGREGADO' in conta.upper():
                agregados_por_mes[mes_reg] += valor
        
        total_agregados = sum(agregados_por_mes.values())
        
        # Buscar faturamento de frete usando vw_container_bi_consolidado
        containers = supabase.query(
            table="vw_container_bi_consolidado",
            select="emissao,vlrtotal,desctpservico",
            filters={}
        )
        
        faturamento_frete = 0
        tipos_frete = ['COMPLEMENTO DE PRECO', 'CTE SUBSTITUTO', 'FRETE NORMAL', 
                      'NOTA DE SERVIÇO TRANSPORTE', 'SUB-CONTRATACAO', 'SUBSTITUIÇÃO SUBCONTRATAÇÃO']
        
        for container in containers:
            emissao = container.get('emissao')
            if not emissao:
                continue
            
            # Extrair ano
            if isinstance(emissao, str):
                ano_reg = int(emissao[:4])
            else:
                ano_reg = emissao.year
                
            if ano_reg != ano:
                continue
            
            desc_servico = container.get('desctpservico', '')
            if desc_servico in tipos_frete:
                faturamento_frete += float(container.get('vlrtotal', 0))
        
        # Calcular variação
        variacao_agregados = (total_agregados / faturamento_frete * 100) if faturamento_frete > 0 else 0
        
        # Dados mensais
        meses_dados = [
            {
                'mes': MESES_PT[m],
                'valor': round(agregados_por_mes.get(m, 0), 2)
            }
            for m in range(1, 13)
        ]
        
        return {
            'ano': ano,
            'total_agregados': round(total_agregados, 2),
            'faturamento_frete': round(faturamento_frete, 2),
            'variacao_percentual': round(variacao_agregados, 2),
            'media_mensal': round(total_agregados / 12, 2) if total_agregados > 0 else 0,
            'meses_dados': meses_dados
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular agregados: {str(e)}")
        return {
            'ano': ano,
            'total_agregados': 0,
            'faturamento_frete': 0,
            'variacao_percentual': 0,
            'media_mensal': 0,
            'meses_dados': []
        }


def calcular_movimentacoes_periodo(ano: int, mes_inicial: int = None, mes_final: int = None, limit: int = 50) -> List[Dict[str, Any]]:
    """
    Busca movimentações detalhadas do período para a tabela de movimentações.
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial do período (opcional)
        mes_final: Mês final do período (opcional)
        limit: Limite de registros a retornar
        
    Returns:
        Lista de movimentações com data, descrição, tipo e valor
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Definir range de meses
        mes_inicio = mes_inicial if mes_inicial else 1
        mes_fim = mes_final if mes_final else 12
        
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,tipo,grupo,grupocodccdesc,conta",
            filters={}
        )
        
        movimentacoes = []
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
            
            # Extrair ano/mês
            if isinstance(data_pago, str):
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
                data_formatada = data_pago[:10]  # YYYY-MM-DD
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month
                data_formatada = data_pago.strftime('%Y-%m-%d')
            
            if ano_reg != ano:
                continue
            
            # Filtrar pelo range de meses
            if mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            tipo = registro.get('tipo')
            grupo = registro.get('grupo', '') or ''
            categoria = registro.get('grupocodccdesc', '') or ''
            conta = registro.get('conta', '') or ''
            valor = float(registro.get('valorpago', 0))
            
            # Determinar tipo da movimentação (Receita ou Despesa)
            if tipo == 1 or '(+)RECEBER' in grupo.upper():
                tipo_mov = 'Receita'
            else:
                tipo_mov = 'Despesa'
            
            # Montar descrição combinando categoria e conta
            descricao_parts = []
            if categoria:
                descricao_parts.append(categoria)
            if conta and conta != categoria:
                descricao_parts.append(conta)
            descricao = ' - '.join(descricao_parts) if descricao_parts else 'Movimentação'
            
            movimentacoes.append({
                'data': data_formatada,
                'descricao': descricao,
                'tipo': tipo_mov,
                'valor': round(valor, 2)
            })
        
        # Ordenar por data decrescente e limitar
        movimentacoes.sort(key=lambda x: x['data'], reverse=True)
        return movimentacoes[:limit]
        
    except Exception as e:
        logger.error(f"Erro ao buscar movimentações: {str(e)}")
        return []
