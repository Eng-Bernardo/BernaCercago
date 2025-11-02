"""
Funções para cálculos e queries da tela de DRE (Demonstração do Resultado do Exercício).
Objetivo: Detalhar custos e despesas operacionais e sua relação com o faturamento.

Fontes de Dados:
- dre: Todas as despesas, custos, classes e categorias
- container_bi: Faturamento de fretes
- posicao_container_bi: Processos e contratos
- pagar_bi: Pagamentos aos agregados
"""

from flask_app.utils.supabase_client import SupabaseClient
from datetime import datetime
from typing import Dict, Any, List
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


def calcular_dre_completo(ano: int, mes_inicial: int = None, mes_final: int = None) -> Dict[str, Any]:
    """
    Calcula todos os indicadores da DRE.
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial (1-12), None = Janeiro
        mes_final: Mês final (1-12), None = Dezembro
        
    Returns:
        Dict com todos os KPIs e análises da DRE
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Definir range de meses
        mes_inicio = mes_inicial if mes_inicial else 1
        mes_fim = mes_final if mes_final else 12
        
        # ========================================
        # 1. BUSCAR DADOS DA TABELA DRE
        # ========================================
        dre_data = supabase.query(
            table="dre",
            select="*",
            filters={}
        )
        
        # Filtrar por período
        despesas_periodo = []
        despesas_por_categoria = defaultdict(float)
        despesas_por_mes = defaultdict(lambda: defaultdict(float))
        
        total_agregados = 0
        total_desp_funcionarios = 0
        total_impostos_faturamento = 0
        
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
            
            # Filtrar por ano e mês
            if ano_reg != ano or mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            valor = float(registro.get('valorpago', 0))
            classe = registro.get('classe', '')
            categoria = registro.get('grupocodccdesc', '')  # grupocodccdesc = CATEGORIA
            
            despesas_periodo.append(registro)
            
            # Total por categoria
            if categoria:
                despesas_por_categoria[categoria] += valor
                despesas_por_mes[mes_reg][categoria] += valor
            
            # KPI 1: Total Agregados (M.O. TERCERIZADA = custos com agregados/terceiros)
            if categoria == 'M. O. TERCERIZADA':
                total_agregados += valor
            
            # KPI 2: Despesas de Funcionários
            if categoria == 'DESPESAS FUNCIONÁRIO':
                total_desp_funcionarios += valor
            
            # KPI 3: Impostos sobre Faturamento
            if categoria == 'IMPOSTO SOBRE FATURAMENTO':
                total_impostos_faturamento += valor
        
        # ========================================
        # 2. BUSCAR FATURAMENTO TOTAL (FAT FRETE)
        # ========================================
        container_data = supabase.query(
            table="container_bi",
            select="emissao,vlrtotal",
            filters={}
        )
        
        total_faturamento = 0
        faturamento_por_mes = defaultdict(float)
        
        for registro in container_data:
            emissao = registro.get('emissao')
            if not emissao:
                continue
            
            if isinstance(emissao, str):
                ano_reg = int(emissao[:4])
                mes_reg = int(emissao[5:7])
            else:
                ano_reg = emissao.year
                mes_reg = emissao.month
            
            if ano_reg != ano or mes_reg < mes_inicio or mes_reg > mes_fim:
                continue
            
            vlr_total = float(registro.get('vlrtotal', 0))
            total_faturamento += vlr_total
            faturamento_por_mes[mes_reg] += vlr_total
        
        # ========================================
        # 3. CALCULAR % AGREGADOS SOBRE FRETE
        # ========================================
        perc_agregados = (total_agregados / total_faturamento * 100) if total_faturamento > 0 else 0
        
        # ========================================
        # 4. MARGEM DE CONTRIBUIÇÃO POR VIAGEM
        # ========================================
        margem_viagens = calcular_margem_por_viagem(ano, mes_inicio, mes_fim)
        
        # ========================================
        # 5. CLASSIFICAR DESPESAS FIXAS VS VARIÁVEIS
        # ========================================
        categorias_fixas = [
            'DESPESAS FUNCIONÁRIO',
            'DESPESAS OPERACIONAIS',
            'DESPESAS ADMINISTRATIVAS',
            'DESPESAS COM INTERNET',
            'DESPESAS DIRETORIA',
            'SEGURO'
        ]
        
        categorias_variaveis = [
            'M. O. TERCERIZADA',
            'DESPESA FROTA PRÓPRIA',
            'IMPOSTO SOBRE FATURAMENTO'
        ]
        
        despesas_fixas_mes = defaultdict(float)
        despesas_variaveis_mes = defaultdict(float)
        
        for mes, categorias in despesas_por_mes.items():
            for categoria, valor in categorias.items():
                # Classificar como fixa ou variável
                if any(cat in categoria.upper() for cat in categorias_fixas):
                    despesas_fixas_mes[mes] += valor
                elif any(cat in categoria.upper() for cat in categorias_variaveis):
                    despesas_variaveis_mes[mes] += valor
                else:
                    # Se não classificado, assume como variável
                    despesas_variaveis_mes[mes] += valor
        
        # ========================================
        # 6. TOP CATEGORIAS DE DESPESA
        # ========================================
        top_categorias = sorted(
            despesas_por_categoria.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        # ========================================
        # 7. PREPARAR DADOS MENSAIS
        # ========================================
        meses_dados = []
        MESES_PT = {
            1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril',
            5: 'Maio', 6: 'Junho', 7: 'Julho', 8: 'Agosto',
            9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
        }
        
        for m in range(mes_inicio, mes_fim + 1):
            receita = faturamento_por_mes.get(m, 0)
            despesas_fixas = despesas_fixas_mes.get(m, 0)
            despesas_variaveis = despesas_variaveis_mes.get(m, 0)
            total_despesas = despesas_fixas + despesas_variaveis
            lucro = receita - total_despesas
            margem_perc = (lucro / receita * 100) if receita > 0 else 0
            
            meses_dados.append({
                'mes': MESES_PT[m],
                'mes_numero': m,
                'receita': round(receita, 2),
                'despesas_fixas': round(despesas_fixas, 2),
                'despesas_variaveis': round(despesas_variaveis, 2),
                'total_despesas': round(total_despesas, 2),
                'lucro': round(lucro, 2),
                'margem_perc': round(margem_perc, 2)
            })
        
        # ========================================
        # 8. RETORNO CONSOLIDADO
        # ========================================
        return {
            'ano': ano,
            'mes_inicial': mes_inicial,
            'mes_final': mes_final,
            
            # KPIs Principais
            'total_agregados': round(total_agregados, 2),
            'total_faturamento': round(total_faturamento, 2),
            'perc_agregados': round(perc_agregados, 2),
            'total_desp_funcionarios': round(total_desp_funcionarios, 2),
            'total_impostos_faturamento': round(total_impostos_faturamento, 2),
            
            # Totais
            'total_despesas_fixas': round(sum(despesas_fixas_mes.values()), 2),
            'total_despesas_variaveis': round(sum(despesas_variaveis_mes.values()), 2),
            'total_despesas': round(sum(despesas_fixas_mes.values()) + sum(despesas_variaveis_mes.values()), 2),
            
            # Análises
            'top_categorias': [
                {'categoria': cat, 'valor': round(val, 2), 
                 'percentual': round(val / total_faturamento * 100, 2) if total_faturamento > 0 else 0}
                for cat, val in top_categorias
            ],
            'margem_viagens': margem_viagens,
            'meses_dados': meses_dados,
            
            # Contadores
            'qtd_categorias': len(despesas_por_categoria)
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular DRE: {str(e)}")
        return {
            'ano': ano,
            'mes_inicial': mes_inicial,
            'mes_final': mes_final,
            'total_agregados': 0,
            'total_faturamento': 0,
            'perc_agregados': 0,
            'total_desp_funcionarios': 0,
            'total_impostos_faturamento': 0,
            'total_despesas_fixas': 0,
            'total_despesas_variaveis': 0,
            'total_despesas': 0,
            'top_categorias': [],
            'margem_viagens': [],
            'meses_dados': [],
            'qtd_categorias': 0
        }


def calcular_margem_por_viagem(ano: int, mes_inicial: int, mes_final: int) -> List[Dict[str, Any]]:
    """
    Calcula a margem de contribuição por viagem/processo.
    
    Margem = Receita (prc_container_bi) - Custo Agregado (pagar_bi via nrocontrato)
    
    Args:
        ano: Ano para análise
        mes_inicial: Mês inicial
        mes_final: Mês final
        
    Returns:
        List de processos com margem calculada
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # 1. Buscar processos com receita
        posicao_data = supabase.query(
            table="posicao_container_bi",
            select="nroprocesso,pagador,emissao,vlrtotal,nrocontrato",
            filters={}
        )
        
        # 2. Agrupar por processo
        processos = {}
        
        for registro in posicao_data:
            emissao = registro.get('emissao')
            if not emissao:
                continue
            
            if isinstance(emissao, str):
                ano_reg = int(emissao[:4])
                mes_reg = int(emissao[5:7])
            else:
                ano_reg = emissao.year
                mes_reg = emissao.month
            
            if ano_reg != ano or mes_reg < mes_inicial or mes_reg > mes_final:
                continue
            
            nro_processo = registro.get('nroprocesso')
            if not nro_processo:
                continue
            
            if nro_processo not in processos:
                processos[nro_processo] = {
                    'processo': nro_processo,
                    'cliente': registro.get('pagador', 'N/I'),
                    'receita': 0,
                    'custo_agregado': 0,
                    'nrocontrato': registro.get('nrocontrato')
                }
            
            processos[nro_processo]['receita'] += float(registro.get('vlrtotal', 0))
        
        # 3. Buscar custos de agregados via pagar_bi
        pagar_data = supabase.query(
            table="pagar_bi",
            select="nrocontrato,valor,pago",
            filters={}
        )
        
        custos_por_contrato = defaultdict(float)
        
        for registro in pagar_data:
            # Apenas considerar pagos (custo realizado)
            if registro.get('pago') == 'S':
                nro_contrato = registro.get('nrocontrato')
                if nro_contrato:
                    valor = float(registro.get('valor', 0))
                    custos_por_contrato[nro_contrato] += valor
        
        # 4. Vincular custos aos processos
        for processo_data in processos.values():
            nro_contrato = processo_data.get('nrocontrato')
            if nro_contrato and nro_contrato in custos_por_contrato:
                processo_data['custo_agregado'] = custos_por_contrato[nro_contrato]
        
        # 5. Calcular margens
        margens = []
        for processo_data in processos.values():
            receita = processo_data['receita']
            custo = processo_data['custo_agregado']
            margem = receita - custo
            margem_perc = (margem / receita * 100) if receita > 0 else 0
            
            margens.append({
                'processo': processo_data['processo'],
                'cliente': processo_data['cliente'],
                'receita': round(receita, 2),
                'custo_agregado': round(custo, 2),
                'margem': round(margem, 2),
                'margem_perc': round(margem_perc, 2)
            })
        
        # Ordenar por margem (menor primeiro - casos críticos)
        margens.sort(key=lambda x: x['margem_perc'])
        
        return margens[:20]  # Top 20 piores margens
        
    except Exception as e:
        logger.error(f"Erro ao calcular margem por viagem: {str(e)}")
        return []


def calcular_despesas_por_categoria_mensal(ano: int) -> Dict[str, List[float]]:
    """
    Calcula despesas por categoria ao longo dos 12 meses.
    Útil para gráficos de evolução.
    
    Args:
        ano: Ano para análise
        
    Returns:
        Dict com categorias e valores mensais
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        dre_data = supabase.query(
            table="dre",
            select="datapago,grupocodccdesc,valorpago",
            filters={}
        )
        
        # Estrutura: {categoria: [jan, fev, mar, ...]}
        categorias_mensais = defaultdict(lambda: [0] * 12)
        
        for registro in dre_data:
            data_pago = registro.get('datapago')
            if not data_pago:
                continue
            
            if isinstance(data_pago, str):
                ano_reg = int(data_pago[:4])
                mes_reg = int(data_pago[5:7])
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month
            
            if ano_reg != ano:
                continue
            
            categoria = registro.get('grupocodccdesc', 'Outros')
            valor = float(registro.get('valorpago', 0))
            
            categorias_mensais[categoria][mes_reg - 1] += valor
        
        # Arredondar valores
        resultado = {}
        for categoria, valores in categorias_mensais.items():
            resultado[categoria] = [round(v, 2) for v in valores]
        
        return resultado
        
    except Exception as e:
        logger.error(f"Erro ao calcular despesas por categoria mensal: {str(e)}")
        return {}
