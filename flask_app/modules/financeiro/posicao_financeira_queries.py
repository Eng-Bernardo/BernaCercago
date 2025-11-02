"""
Funções para cálculos e queries da tela de Posição Financeira.
Objetivo: Fornecer uma "foto" instantânea da saúde financeira.

Fontes de Dados:
- receber_bi: Contas a Receber
- pagar_bi: Contas a Pagar  
- saldo_contas (futuro): Saldos bancários
"""

from flask_app.utils.supabase_client import SupabaseClient
from datetime import datetime, timedelta
from typing import Dict, Any, List
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


def calcular_posicao_financeira() -> Dict[str, Any]:
    """
    Calcula a posição financeira atual da empresa.
    
    KPIs Principais:
    - Saldo das Contas (por enquanto fixo/manual)
    - Total Contas a Receber (pago = 'N')
    - Total Contas a Pagar (PAGO = 'N')
    - Saldo Cercargo (Saldo Contas + Total a Receber)
    
    Returns:
        Dict com todos os KPIs e métricas da posição financeira
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # ========================================
        # 1. CONTAS A RECEBER
        # ========================================
        receber_data = supabase.query(
            table="receber_bi",
            select="*",
            filters={}
        )
        
        total_receber = 0
        total_receber_vencido = 0
        total_receber_a_vencer = 0
        contas_receber_vencidas = []
        aging_receber = {
            'a_vencer': 0,
            'vencido_0_15': 0,
            'vencido_16_30': 0,
            'vencido_31_60': 0,
            'vencido_60_plus': 0
        }
        clientes_inadimplencia = defaultdict(float)
        
        hoje = datetime.now().date()
        
        for registro in receber_data:
            pago = registro.get('pago', 'N')
            
            # Apenas considerar não pagos
            if pago != 'N':
                continue
            
            valor = float(registro.get('valor', 0))
            vencimento = registro.get('vencimento')
            cliente = registro.get('cliente', 'Não informado')
            
            total_receber += valor
            
            # Calcular dias de atraso
            if vencimento:
                if isinstance(vencimento, str):
                    vencimento_date = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                else:
                    vencimento_date = vencimento
                
                dias_atraso = (hoje - vencimento_date).days
                
                # Classificar aging
                if dias_atraso < 0:
                    # A vencer
                    total_receber_a_vencer += valor
                    aging_receber['a_vencer'] += valor
                else:
                    # Vencido
                    total_receber_vencido += valor
                    clientes_inadimplencia[cliente] += valor
                    
                    if dias_atraso <= 15:
                        aging_receber['vencido_0_15'] += valor
                    elif dias_atraso <= 30:
                        aging_receber['vencido_16_30'] += valor
                    elif dias_atraso <= 60:
                        aging_receber['vencido_31_60'] += valor
                    else:
                        aging_receber['vencido_60_plus'] += valor
                    
                    # Adicionar à lista de vencidas
                    if dias_atraso > 0:
                        contas_receber_vencidas.append({
                            'cliente': cliente,
                            'valor': round(valor, 2),
                            'vencimento': vencimento_date.strftime('%d/%m/%Y'),
                            'dias_atraso': dias_atraso,
                            'documento': registro.get('documento', '-')
                        })
        
        # Ordenar por dias de atraso (maior primeiro)
        contas_receber_vencidas.sort(key=lambda x: x['dias_atraso'], reverse=True)
        
        # Top 5 Inadimplentes
        top_inadimplentes = sorted(
            [{'cliente': cliente, 'valor': round(valor, 2)} 
             for cliente, valor in clientes_inadimplencia.items()],
            key=lambda x: x['valor'],
            reverse=True
        )[:5]
        
        # ========================================
        # 2. CONTAS A PAGAR
        # ========================================
        pagar_data = supabase.query(
            table="pagar_bi",
            select="*",
            filters={}
        )
        
        total_pagar = 0
        total_pagar_vencido = 0
        total_pagar_a_vencer = 0
        proximos_vencimentos = []
        
        for registro in pagar_data:
            pago = registro.get('PAGO', 'N')
            
            # Apenas considerar não pagos
            if pago != 'N':
                continue
            
            valor = float(registro.get('VALOR', 0))
            vencimento = registro.get('VENCIMENTO')
            fornecedor = registro.get('FORNECEDOR', 'Não informado')
            documento = registro.get('DOCUMENTO', '-')
            
            total_pagar += valor
            
            # Calcular dias até vencimento
            if vencimento:
                if isinstance(vencimento, str):
                    vencimento_date = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                else:
                    vencimento_date = vencimento
                
                dias_vencimento = (vencimento_date - hoje).days
                
                if dias_vencimento < 0:
                    total_pagar_vencido += valor
                else:
                    total_pagar_a_vencer += valor
                
                # Próximos 30 dias
                if dias_vencimento <= 30:
                    proximos_vencimentos.append({
                        'fornecedor': fornecedor,
                        'documento': documento,
                        'valor': round(valor, 2),
                        'vencimento': vencimento_date.strftime('%d/%m/%Y'),
                        'dias_vencimento': dias_vencimento,
                        'status': 'Vencido' if dias_vencimento < 0 else f'{dias_vencimento}d'
                    })
        
        # Ordenar por vencimento (mais próximo primeiro)
        proximos_vencimentos.sort(key=lambda x: x['dias_vencimento'])
        
        # ========================================
        # 3. SALDO DAS CONTAS (TEMPORÁRIO - FIXO)
        # ========================================
        # TODO: Integrar com tabela de saldos bancários quando disponível
        saldo_contas = 50000.00  # Valor fixo temporário
        
        # ========================================
        # 4. INDICADORES CALCULADOS
        # ========================================
        
        # Saldo Cercargo = Saldo Contas + Total a Receber
        saldo_cercargo = saldo_contas + total_receber
        
        # Indicador de Inadimplência (%)
        inadimplencia_perc = (total_receber_vencido / total_receber * 100) if total_receber > 0 else 0
        
        # Prazo Médio de Recebimento (PMR)
        pmr = calcular_prazo_medio_recebimento()
        
        # Prazo Médio de Pagamento (PMP)
        pmp = calcular_prazo_medio_pagamento()
        
        # ========================================
        # 5. RETORNO CONSOLIDADO
        # ========================================
        return {
            # KPIs Principais
            'saldo_contas': round(saldo_contas, 2),
            'total_receber': round(total_receber, 2),
            'total_receber_vencido': round(total_receber_vencido, 2),
            'total_receber_a_vencer': round(total_receber_a_vencer, 2),
            'total_pagar': round(total_pagar, 2),
            'total_pagar_vencido': round(total_pagar_vencido, 2),
            'total_pagar_a_vencer': round(total_pagar_a_vencer, 2),
            'saldo_cercargo': round(saldo_cercargo, 2),
            
            # Indicadores de Gestão
            'inadimplencia_perc': round(inadimplencia_perc, 2),
            'pmr': pmr,
            'pmp': pmp,
            
            # Aging List
            'aging_receber': {
                'a_vencer': round(aging_receber['a_vencer'], 2),
                'vencido_0_15': round(aging_receber['vencido_0_15'], 2),
                'vencido_16_30': round(aging_receber['vencido_16_30'], 2),
                'vencido_31_60': round(aging_receber['vencido_31_60'], 2),
                'vencido_60_plus': round(aging_receber['vencido_60_plus'], 2)
            },
            
            # Listas Detalhadas
            'contas_receber_vencidas': contas_receber_vencidas[:20],  # Top 20
            'proximos_vencimentos': proximos_vencimentos[:20],  # Top 20
            'top_inadimplentes': top_inadimplentes,
            
            # Contadores
            'qtd_receber_vencido': len(contas_receber_vencidas),
            'qtd_pagar_proximo': len(proximos_vencimentos)
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular posição financeira: {str(e)}")
        return {
            'saldo_contas': 0,
            'total_receber': 0,
            'total_receber_vencido': 0,
            'total_receber_a_vencer': 0,
            'total_pagar': 0,
            'total_pagar_vencido': 0,
            'total_pagar_a_vencer': 0,
            'saldo_cercargo': 0,
            'inadimplencia_perc': 0,
            'pmr': 0,
            'pmp': 0,
            'aging_receber': {
                'a_vencer': 0,
                'vencido_0_15': 0,
                'vencido_16_30': 0,
                'vencido_31_60': 0,
                'vencido_60_plus': 0
            },
            'contas_receber_vencidas': [],
            'proximos_vencimentos': [],
            'top_inadimplentes': [],
            'qtd_receber_vencido': 0,
            'qtd_pagar_proximo': 0
        }


def calcular_prazo_medio_recebimento() -> int:
    """
    Calcula o Prazo Médio de Recebimento (PMR).
    PMR = Média de dias entre emissao e dataPag dos títulos pagos.
    
    Returns:
        int: Prazo médio em dias
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        receber_data = supabase.query(
            table="receber_bi",
            select="emissao,dataPag,pago",
            filters={}
        )
        
        prazos = []
        
        for registro in receber_data:
            pago = registro.get('pago', 'N')
            
            # Apenas títulos pagos
            if pago != 'S':
                continue
            
            emissao = registro.get('emissao')
            data_pag = registro.get('dataPag')
            
            if emissao and data_pag:
                if isinstance(emissao, str):
                    emissao_date = datetime.strptime(emissao[:10], '%Y-%m-%d').date()
                else:
                    emissao_date = emissao
                
                if isinstance(data_pag, str):
                    data_pag_date = datetime.strptime(data_pag[:10], '%Y-%m-%d').date()
                else:
                    data_pag_date = data_pag
                
                prazo = (data_pag_date - emissao_date).days
                if prazo >= 0:  # Apenas prazos válidos
                    prazos.append(prazo)
        
        if prazos:
            return round(sum(prazos) / len(prazos))
        
        return 0
        
    except Exception as e:
        logger.error(f"Erro ao calcular PMR: {str(e)}")
        return 0


def calcular_prazo_medio_pagamento() -> int:
    """
    Calcula o Prazo Médio de Pagamento (PMP).
    PMP = Média de dias entre EMISSAO e DATA_PAG dos títulos pagos.
    
    Returns:
        int: Prazo médio em dias
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        pagar_data = supabase.query(
            table="pagar_bi",
            select="EMISSAO,DATA_PAG,PAGO",
            filters={}
        )
        
        prazos = []
        
        for registro in pagar_data:
            pago = registro.get('PAGO', 'N')
            
            # Apenas títulos pagos
            if pago != 'S':
                continue
            
            emissao = registro.get('EMISSAO')
            data_pag = registro.get('DATA_PAG')
            
            if emissao and data_pag:
                if isinstance(emissao, str):
                    emissao_date = datetime.strptime(emissao[:10], '%Y-%m-%d').date()
                else:
                    emissao_date = emissao
                
                if isinstance(data_pag, str):
                    data_pag_date = datetime.strptime(data_pag[:10], '%Y-%m-%d').date()
                else:
                    data_pag_date = data_pag
                
                prazo = (data_pag_date - emissao_date).days
                if prazo >= 0:  # Apenas prazos válidos
                    prazos.append(prazo)
        
        if prazos:
            return round(sum(prazos) / len(prazos))
        
        return 0
        
    except Exception as e:
        logger.error(f"Erro ao calcular PMP: {str(e)}")
        return 0


def calcular_fluxo_projetado(dias: int = 30) -> Dict[str, Any]:
    """
    Calcula o fluxo de caixa projetado para os próximos X dias.
    
    Args:
        dias: Número de dias para projeção (padrão 30)
        
    Returns:
        Dict com projeção de entradas, saídas e saldo
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        hoje = datetime.now().date()
        data_limite = hoje + timedelta(days=dias)
        
        # Recebimentos projetados
        receber_data = supabase.query(
            table="receber_bi",
            select="vencimento,valor,pago",
            filters={}
        )
        
        total_entradas = 0
        for registro in receber_data:
            if registro.get('pago') != 'N':
                continue
            
            vencimento = registro.get('vencimento')
            if vencimento:
                if isinstance(vencimento, str):
                    vencimento_date = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                else:
                    vencimento_date = vencimento
                
                if hoje <= vencimento_date <= data_limite:
                    total_entradas += float(registro.get('valor', 0))
        
        # Pagamentos projetados
        pagar_data = supabase.query(
            table="pagar_bi",
            select="VENCIMENTO,VALOR,PAGO",
            filters={}
        )
        
        total_saidas = 0
        for registro in pagar_data:
            if registro.get('PAGO') != 'N':
                continue
            
            vencimento = registro.get('VENCIMENTO')
            if vencimento:
                if isinstance(vencimento, str):
                    vencimento_date = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                else:
                    vencimento_date = vencimento
                
                if hoje <= vencimento_date <= data_limite:
                    total_saidas += float(registro.get('VALOR', 0))
        
        saldo_projetado = total_entradas - total_saidas
        
        return {
            'dias': dias,
            'total_entradas': round(total_entradas, 2),
            'total_saidas': round(total_saidas, 2),
            'saldo_projetado': round(saldo_projetado, 2)
        }
        
    except Exception as e:
        logger.error(f"Erro ao calcular fluxo projetado: {str(e)}")
        return {
            'dias': dias,
            'total_entradas': 0,
            'total_saidas': 0,
            'saldo_projetado': 0
        }
