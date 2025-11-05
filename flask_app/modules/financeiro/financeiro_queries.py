"""
Funções para consolidação de dados do Dashboard Executivo Financeiro.
Combina dados de todos os módulos financeiros para visão estratégica.
"""

from flask_app.utils.supabase_client import SupabaseClient
from datetime import datetime
from typing import Dict, Any, List
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)

MESES_PT = {
    1: 'Jan', 2: 'Fev', 3: 'Mar', 4: 'Abr',
    5: 'Mai', 6: 'Jun', 7: 'Jul', 8: 'Ago',
    9: 'Set', 10: 'Out', 11: 'Nov', 12: 'Dez'
}


def consolidar_dados_executivo(ano: int = None) -> Dict[str, Any]:
    """
    Consolida dados de todos os módulos financeiros para o Dashboard Executivo.
    
    Args:
        ano: Ano para análise (padrão: ano com mais dados disponível)
        
    Returns:
        Dict com todos os KPIs e dados para visualizações:
        - kpis: Indicadores principais (faturamento, margem, caixa, etc)
        - faturamento_mensal: Dados mensais de receita
        - margem_mensal: Evolução da margem operacional
        - composicao_receita: Breakdown por tipo de serviço
        - fluxo_caixa: Projeção de entradas e saídas
        - top_clientes: Maiores faturamentos
        - despesas_categoria: Principais categorias de custo
    """
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # ====================
        # 0. DETERMINAR ANO (usar ano com mais dados se não especificado)
        # ====================
        # Buscar anos disponíveis usando ORDER BY DESC para pegar registros mais recentes
        logger.info("Buscando anos disponíveis (registros recentes)...")
        
        try:
            # Buscar registros mais recentes primeiro (ORDER BY emissao DESC)
            # container_bi tem ~9663 registros, buscar 7000 deve incluir todos os anos relevantes
            container_recent = supabase.query(
                table="container_bi",
                select="emissao",
                filters={},
                order="emissao.desc",
                limit=7000
            )
            
            anos_disponiveis = defaultdict(int)
            for reg in container_recent:
                emissao = reg.get('emissao')
                if emissao:
                    try:
                        ano_reg = int(emissao[:4]) if isinstance(emissao, str) else emissao.year
                        anos_disponiveis[ano_reg] += 1
                    except:
                        pass
            
            logger.info(f"Anos encontrados (amostra recente): {dict(anos_disponiveis)}")
            
        except Exception as e:
            logger.error(f"Erro ao buscar anos: {e}")
            anos_disponiveis = defaultdict(int)
        
        if ano is None:
            # Auto-detectar melhor ano
            if anos_disponiveis:
                # Priorizar ano mais recente que tenha dados significativos (min 50 registros)
                # Isso evita pegar anos com apenas alguns registros de teste
                anos_validos = [(ano_val, count) for ano_val, count in anos_disponiveis.items() if count >= 50]
                if anos_validos:
                    # Usar o ano mais recente entre os que têm dados suficientes
                    ano = max(anos_validos, key=lambda x: x[0])[0]
                    logger.info(f"Ano selecionado (mais recente com dados): {ano} ({anos_disponiveis[ano]} registros)")
                else:
                    # Se nenhum ano tem 50+ registros, usar o que tem mais dados
                    ano = max(anos_disponiveis.items(), key=lambda x: x[1])[0]
                    logger.info(f"Ano selecionado (mais dados): {ano} ({anos_disponiveis[ano]} registros)")
            else:
                ano = datetime.now().year
                logger.warning(f"Nenhum dado encontrado, usando ano atual: {ano}")
        
        logger.info(f"Consolidando dados executivo para ano: {ano}")
        
        # Guardar lista de anos disponíveis para o filtro
        anos_disponiveis_list = sorted([a for a in anos_disponiveis.keys()], reverse=True) if anos_disponiveis else [ano]
        
        # Verificar se o ano tem dados mínimos
        if ano not in anos_disponiveis or anos_disponiveis[ano] < 10:
            logger.warning(f"Ano {ano} não tem dados suficientes. Disponíveis: {anos_disponiveis_list}")
            return {
                'ano': ano,
                'anos_disponiveis': anos_disponiveis_list,
                'periodo': f'Sem dados para {ano}',
                'kpis': {
                    'faturamento_total': 0,
                    'resultado_operacional': 0,
                    'margem_percentual': 0,
                    'saldo_caixa': 0,
                    'contas_receber': 0,
                    'contas_pagar': 0,
                    'receber_vencido': 0,
                    'pagar_vencido': 0,
                    'indice_liquidez': 0,
                    'total_viagens': 0,
                    'ticket_medio': 0
                },
                'faturamento_mensal': {'labels': [], 'valores': [], 'custos': []},
                'margem_mensal': {'labels': [], 'valores': []},
                'composicao_receita': {'labels': [], 'valores': []},
                'top_clientes': [],
                'despesas_categoria': [],
                'top_motoristas': [],
                'top_trechos': []
            }
        
        # ====================
        # 1. FATURAMENTO TOTAL
        # ====================
        container_data = supabase.query(
            table="container_bi",
            select="emissao,vlrtotal,nome,desctpservico",
            filters={},
            limit=10000
        )
        
        logger.info(f"Total de registros container_bi: {len(container_data)}")
        
        total_faturamento = 0
        faturamento_por_mes = defaultdict(float)
        faturamento_por_cliente = defaultdict(float)
        faturamento_por_tipo = defaultdict(float)
        registros_processados = 0
        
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
            
            if ano_reg != ano:
                continue
            
            registros_processados += 1
            vlr_total = float(registro.get('vlrtotal', 0))
            cliente = registro.get('nome', 'Não identificado')  # nome = nome do cliente
            tipo_op = registro.get('desctpservico', 'Outros')  # desctpservico = tipo de serviço
            
            total_faturamento += vlr_total
            faturamento_por_mes[mes_reg] += vlr_total
            faturamento_por_cliente[cliente] += vlr_total
            faturamento_por_tipo[tipo_op] += vlr_total
        
        logger.info(f"Faturamento: {registros_processados} registros do ano {ano}, Total: R$ {total_faturamento:,.2f}")
        
        # ====================
        # 2. CUSTOS E DESPESAS
        # ====================
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,classe,grupocodccdesc",
            filters={},
            limit=10000
        )
        
        total_custos = 0
        custos_por_mes = defaultdict(float)
        custos_por_categoria = defaultdict(float)
        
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
            
            valor = float(registro.get('valorpago', 0))
            categoria = registro.get('grupocodccdesc', 'Outros')
            
            total_custos += valor
            custos_por_mes[mes_reg] += valor
            custos_por_categoria[categoria] += valor
        
        # ====================
        # 3. MARGEM OPERACIONAL
        # ====================
        resultado_operacional = total_faturamento - total_custos
        margem_percentual = (resultado_operacional / total_faturamento * 100) if total_faturamento > 0 else 0
        
        # ====================
        # 4. POSIÇÃO DE CAIXA (Estimativa baseada no resultado)
        # ====================
        saldo_caixa = resultado_operacional * 0.25  # 25% do resultado como estimativa de caixa
        
        # ====================
        # 5. CONTAS A RECEBER (usando receber_bi)
        # ====================
        try:
            receber_data = supabase.query(
                table="receber_bi",
                select="valor,vencimento,pago",
                filters={},
                limit=10000
            )
            
            contas_receber = 0
            receber_vencido = 0
            hoje = datetime.now().date()
            
            for registro in receber_data:
                pago = registro.get('pago', 'N')
                
                # Apenas títulos não pagos
                if pago != 'N':
                    continue
                
                valor = float(registro.get('valor', 0))
                vencimento = registro.get('vencimento')
                
                contas_receber += valor
                
                # Verificar vencimento
                if vencimento:
                    if isinstance(vencimento, str):
                        try:
                            data_venc = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                            if data_venc < hoje:
                                receber_vencido += valor
                        except:
                            pass
        except Exception as e:
            logger.warning(f"Erro ao buscar contas a receber: {e}")
            contas_receber = 0
            receber_vencido = 0
        
        # ====================
        # 6. CONTAS A PAGAR
        # ====================
        try:
            pagar_data = supabase.query(
                table="pagar_bi",
                select="valor,vencimento,pago",
                filters={},
                limit=10000
            )
            
            contas_pagar = 0
            pagar_vencido = 0
            hoje = datetime.now().date()
            
            for registro in pagar_data:
                pago = str(registro.get('pago', 'N')).upper()
                if pago == 'S':
                    continue
                
                valor = float(registro.get('valor', 0))
                vencimento = registro.get('vencimento')
                
                contas_pagar += valor
                
                if vencimento:
                    if isinstance(vencimento, str):
                        try:
                            data_venc = datetime.strptime(vencimento[:10], '%Y-%m-%d').date()
                            if data_venc < hoje:
                                pagar_vencido += valor
                        except:
                            pass
        except Exception as e:
            logger.warning(f"Erro ao buscar contas a pagar: {e}")
            contas_pagar = 0
            pagar_vencido = 0
        
        # ====================
        # 7. LIQUIDEZ
        # ====================
        posicao_total = saldo_caixa + contas_receber
        indice_liquidez = (posicao_total / contas_pagar) if contas_pagar > 0 else 0
        
        # ====================
        # 8. ANÁLISE DE MOTORISTAS E TRECHOS
        # ====================
        # Buscar viagens e performance de motoristas
        try:
            from flask_app.modules.financeiro.motoristas_queries import calcular_analise_motoristas
            motoristas_data = calcular_analise_motoristas(ano=ano, mes_inicial=1, mes_final=12, motoristas_filtro=None)
            total_viagens = motoristas_data.get('total_viagens', 0)
            ticket_medio = motoristas_data.get('ticket_medio_global', 0)
            
            # Top 5 motoristas - vem da lista 'motoristas'
            motoristas_lista = motoristas_data.get('motoristas', [])
            top_motoristas = []
            
            for m in motoristas_lista[:5]:
                top_motoristas.append({
                    'nome': m.get('nome', 'Não identificado'),
                    'viagens': m.get('qtd_viagens', 0),
                    'faturamento': m.get('total_faturado', 0),
                    'ticket_medio': m.get('ticket_medio', 0)
                })
            
            logger.info(f"Top motoristas: {len(top_motoristas)} encontrados de {len(motoristas_lista)} total")
        except Exception as e:
            logger.warning(f"Erro ao buscar motoristas: {e}", exc_info=True)
            total_viagens = 0
            ticket_medio = 0
            top_motoristas = []
        
        # Buscar top trechos (origem-destino) da posicao_container_bi
        try:
            posicao_data = supabase.query(
                table="posicao_container_bi",
                select="origem,destino,vlrtotal,emissao",
                filters={},
                limit=10000
            )
            
            trechos_count = defaultdict(lambda: {'viagens': 0, 'valor': 0})
            
            for registro in posicao_data:
                emissao = registro.get('emissao')
                if not emissao:
                    continue
                
                if isinstance(emissao, str):
                    ano_reg = int(emissao[:4])
                else:
                    ano_reg = emissao.year
                
                if ano_reg != ano:
                    continue
                
                origem = registro.get('origem', 'N/A')
                destino = registro.get('destino', 'N/A')
                
                if origem and destino and origem != 'N/A' and destino != 'N/A':
                    trecho = f"{origem} → {destino}"
                    trechos_count[trecho]['viagens'] += 1
                    trechos_count[trecho]['valor'] += float(registro.get('vlrtotal', 0) or 0)
            
            # Top 5 trechos
            top_trechos = sorted(
                [{'trecho': k, 'viagens': v['viagens'], 'valor': v['valor']} 
                 for k, v in trechos_count.items()],
                key=lambda x: x['viagens'],
                reverse=True
            )[:5]
        except Exception as e:
            logger.warning(f"Erro ao buscar trechos: {e}")
            top_trechos = []
        
        # ====================
        # 9. PREPARAR DADOS MENSAIS
        # ====================
        faturamento_mensal_array = []
        margem_mensal_array = []
        meses_labels = []
        
        for mes in range(1, 13):
            fat_mes = faturamento_por_mes.get(mes, 0)
            custo_mes = custos_por_mes.get(mes, 0)
            margem_mes = fat_mes - custo_mes
            margem_perc = (margem_mes / fat_mes * 100) if fat_mes > 0 else 0
            
            faturamento_mensal_array.append(round(fat_mes, 2))
            margem_mensal_array.append(round(margem_perc, 2))
            meses_labels.append(MESES_PT[mes])
        
        # ====================
        # 10. TOP CLIENTES
        # ====================
        top_clientes = sorted(
            faturamento_por_cliente.items(),
            key=lambda x: x[1],
            reverse=True
        )[:10]
        
        # ====================
        # 11. COMPOSIÇÃO RECEITA
        # ====================
        composicao_labels = []
        composicao_valores = []
        for tipo, valor in sorted(faturamento_por_tipo.items(), key=lambda x: x[1], reverse=True)[:5]:
            composicao_labels.append(tipo)
            composicao_valores.append(round(valor, 2))
        
        # ====================
        # 12. TOP CATEGORIAS DESPESA
        # ====================
        top_despesas = sorted(
            custos_por_categoria.items(),
            key=lambda x: x[1],
            reverse=True
        )[:8]
        
        # ====================
        # RETORNO CONSOLIDADO
        # ====================
        logger.info(f"✅ Dashboard executivo consolidado com sucesso!")
        logger.info(f"   - Faturamento: R$ {total_faturamento:,.2f}")
        logger.info(f"   - Custos: R$ {total_custos:,.2f}")
        logger.info(f"   - Resultado: R$ {resultado_operacional:,.2f}")
        logger.info(f"   - Margem: {margem_percentual:.1f}%")
        
        return {
            'ano': ano,
            'anos_disponiveis': anos_disponiveis_list,
            'periodo': f'Janeiro a Dezembro de {ano}',
            
            # KPIs Principais
            'kpis': {
                'faturamento_total': round(total_faturamento, 2),
                'resultado_operacional': round(resultado_operacional, 2),
                'margem_percentual': round(margem_percentual, 2),
                'saldo_caixa': round(saldo_caixa, 2),
                'contas_receber': round(contas_receber, 2),
                'contas_pagar': round(contas_pagar, 2),
                'receber_vencido': round(receber_vencido, 2),
                'pagar_vencido': round(pagar_vencido, 2),
                'indice_liquidez': round(indice_liquidez, 2),
                'total_viagens': total_viagens,
                'ticket_medio': round(ticket_medio, 2)
            },
            
            # Dados para Gráficos
            'faturamento_mensal': {
                'labels': meses_labels,
                'valores': faturamento_mensal_array,
                'custos': [round(custos_por_mes.get(m, 0), 2) for m in range(1, 13)]
            },
            
            'margem_mensal': {
                'labels': meses_labels,
                'valores': margem_mensal_array
            },
            
            'composicao_receita': {
                'labels': composicao_labels,
                'valores': composicao_valores
            },
            
            'top_clientes': [
                {'nome': nome, 'valor': round(valor, 2)}
                for nome, valor in top_clientes
            ],
            
            'despesas_categoria': [
                {'categoria': cat, 'valor': round(valor, 2)}
                for cat, valor in top_despesas
            ],
            
            'top_motoristas': top_motoristas,
            
            'top_trechos': top_trechos
        }
    
    except Exception as e:
        logger.error(f"ERRO ao consolidar dados executivo: {str(e)}", exc_info=True)
        # Retornar estrutura vazia em caso de erro
        ano_fallback = ano if ano else datetime.now().year
        return {
            'ano': ano_fallback,
            'anos_disponiveis': [ano_fallback],
            'periodo': f'Dados indisponíveis para {ano_fallback}',
            'kpis': {
                'faturamento_total': 0,
                'resultado_operacional': 0,
                'margem_percentual': 0,
                'saldo_caixa': 0,
                'contas_receber': 0,
                'contas_pagar': 0,
                'receber_vencido': 0,
                'pagar_vencido': 0,
                'indice_liquidez': 0,
                'total_viagens': 0,
                'ticket_medio': 0
            },
            'faturamento_mensal': {'labels': [], 'valores': [], 'custos': []},
            'margem_mensal': {'labels': [], 'valores': []},
            'composicao_receita': {'labels': [], 'valores': []},
            'top_clientes': [],
            'despesas_categoria': [],
            'top_motoristas': [],
            'top_trechos': []
        }
