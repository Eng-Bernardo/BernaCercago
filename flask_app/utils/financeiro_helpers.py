"""Helpers para cálculos financeiros - Replicando medidas do Power BI."""

from typing import Dict, List, Any, Optional
from datetime import datetime, date, timedelta
from decimal import Decimal
from collections import defaultdict

from .supabase_client import get_supabase_client


class FinanceiroCalculator:
    """Classe para cálculos financeiros baseados nas medidas do Power BI."""
    
    def __init__(self):
        self.supabase = get_supabase_client()
    
    # =====================================================
    # FUNÇÕES DE CONSULTA AO SUPABASE
    # =====================================================
    
    def get_dre_data(self, data_inicio: str = None, data_fim: str = None) -> List[Dict]:
        """Busca dados da tabela DRE."""
        filters = {}
        if data_inicio:
            filters['datapago'] = f'gte.{data_inicio}'
        if data_fim:
            filters['datapago'] = f'lte.{data_fim}'
        
        return self.supabase.query('dre', filters=filters, order='datapago.desc')
    
    def get_container_data(self, data_inicio: str = None, data_fim: str = None) -> List[Dict]:
        """Busca dados da tabela container_bi."""
        filters = {}
        if data_inicio:
            filters['emissao'] = f'gte.{data_inicio}'
        if data_fim:
            filters['emissao'] = f'lte.{data_fim}'
        
        return self.supabase.query('container_bi', filters=filters, order='emissao.desc')
    
    def get_receber_data(self, apenas_aberto: bool = False) -> List[Dict]:
        """Busca dados da tabela receber_bi."""
        filters = {}
        if apenas_aberto:
            filters['pago'] = 'eq.N'
        
        return self.supabase.query('receber_bi', filters=filters, order='vencimento.asc')
    
    def get_pagar_data(self, apenas_aberto: bool = False) -> List[Dict]:
        """Busca dados da tabela pagar_bi."""
        filters = {}
        if apenas_aberto:
            filters['pago'] = 'eq.N'
        
        return self.supabase.query('pagar_bi', filters=filters, order='vencimento.asc')
    
    def get_posicao_container_data(self) -> List[Dict]:
        """Busca dados da tabela posicao_container_bi."""
        return self.supabase.query('posicao_container_bi', order='emissao.desc')
    
    # =====================================================
    # MEDIDAS DO POWER BI - DRE
    # =====================================================
    
    def calc_total_faturado(self, containers: List[Dict]) -> Decimal:
        """
        Total_faturado_dbfrete = SUM(container_dbfrete[VLR_TOTAL])
        """
        return sum(Decimal(str(c.get('vlrtotal', 0) or 0)) for c in containers)
    
    def calc_fat_frete(self, containers: List[Dict]) -> Decimal:
        """
        FAT FRETE db_frete = CALCULATE(SUM(container_dbfrete[VLR_TOTAL]),
        container_dbfrete[desc_tp_servico]="COMPLEMENTO DE PRECO" ||
        container_dbfrete[desc_tp_servico]="CTE SUBSTITUTO" ||
        container_dbfrete[desc_tp_servico]="FRETE NORMAL" ||
        container_dbfrete[desc_tp_servico]="NOTA DE SERVIÇO TRANSPORTE" ||
        container_dbfrete[desc_tp_servico]="SUB-CONTRATACAO" ||
        container_dbfrete[desc_tp_servico]="SUBSTITUIÇÃO SUBCONTRATAÇÃO")
        """
        servicos_frete = [
            "COMPLEMENTO DE PRECO", "CTE SUBSTITUTO", "FRETE NORMAL",
            "NOTA DE SERVIÇO TRANSPORTE", "SUB-CONTRATACAO", 
            "SUBSTITUIÇÃO SUBCONTRATAÇÃO"
        ]
        
        return sum(
            Decimal(str(c.get('vlrtotal', 0) or 0)) 
            for c in containers 
            if c.get('desctpservico') in servicos_frete
        )
    
    def calc_fat_armazenagem(self, containers: List[Dict]) -> Decimal:
        """
        FAT ARMAZENAGEM db_frete = CALCULATE(SUM(container_dbfrete[VLR_TOTAL]),
        container_dbfrete[desc_tp_servico]="ARMAZENAGEM" ||
        container_dbfrete[desc_tp_servico]="NOTA DE SERVIÇO ARMAZENAGEM")
        """
        servicos_armazenagem = ["ARMAZENAGEM", "NOTA DE SERVIÇO ARMAZENAGEM"]
        
        return sum(
            Decimal(str(c.get('vlrtotal', 0) or 0)) 
            for c in containers 
            if c.get('desctpservico') in servicos_armazenagem
        )
    
    def calc_percentual_armazenagem(self, containers: List[Dict]) -> float:
        """
        % Armazenagem db_frete = DIVIDE([FAT ARMAZENAGEM db_frete],[Total_faturado_dbfrete])
        """
        total = self.calc_total_faturado(containers)
        armazenagem = self.calc_fat_armazenagem(containers)
        
        if total == 0:
            return 0.0
        
        return float(armazenagem / total)
    
    def calc_percentual_frete(self, containers: List[Dict]) -> float:
        """
        % Frete db_frete = DIVIDE([FAT FRETE db_frete],[Total_faturado_dbfrete])
        """
        total = self.calc_total_faturado(containers)
        frete = self.calc_fat_frete(containers)
        
        if total == 0:
            return 0.0
        
        return float(frete / total)
    
    def calc_total_agregados(self, dre_data: List[Dict]) -> Decimal:
        """
        Total Agregados db_frete = CALCULATE(SUM('receita_despesa_dbfrete'[VALOR_PAGO]),
        'receita_despesa_dbfrete'[CLASSE]="AGREGADOS")
        """
        return sum(
            Decimal(str(d.get('valorpago', 0) or 0)) 
            for d in dre_data 
            if d.get('classe') == 'AGREGADOS'
        )
    
    def calc_variacao_agregados_sobre_faturamento(self, containers: List[Dict], dre_data: List[Dict]) -> float:
        """
        VARIAÇÃO AGREGADOS SOB FATURAMENTO db_frete = DIVIDE([Total Agregados db_frete],[FAT FRETE db_frete])
        """
        frete = self.calc_fat_frete(containers)
        agregados = self.calc_total_agregados(dre_data)
        
        if frete == 0:
            return 0.0
        
        return float(agregados / frete)
    
    def calc_desp_funcionarios(self, dre_data: List[Dict]) -> Decimal:
        """
        Desp. Funcionários db_frete = CALCULATE(SUM('receita_despesa_dbfrete'[VALOR_PAGO]),
        receita_despesa_dbfrete[CATEGORIA]="DESPESAS FUNCIONÁRIO")
        """
        return sum(
            Decimal(str(d.get('valorpago', 0) or 0)) 
            for d in dre_data 
            if d.get('grupocodccdesc') == 'DESPESAS FUNCIONÁRIO'
        )
    
    def calc_total_impostos(self, dre_data: List[Dict]) -> Decimal:
        """
        Total Impostos db_frete = CALCULATE(SUM(receita_despesa_dbfrete[VALOR_PAGO]),
        receita_despesa_dbfrete[CATEGORIA]="IMPOSTO SOBRE FATURAMENTO")
        """
        return sum(
            Decimal(str(d.get('valorpago', 0) or 0)) 
            for d in dre_data 
            if d.get('grupocodccdesc') == 'IMPOSTO SOBRE FATURAMENTO'
        )
    
    # =====================================================
    # MEDIDAS DO POWER BI - FLUXO DE CAIXA
    # =====================================================
    
    def calc_entradas_fluxo_caixa(self, dre_data: List[Dict]) -> Decimal:
        """
        Entradas Fluxo de Caixa db_frete = CALCULATE(SUM(receita_despesa_dbfrete[VALOR_PAGO]),
        receita_despesa_dbfrete[TIPO]="RECEITA")
        """
        return sum(
            Decimal(str(d.get('valorpago', 0) or 0)) 
            for d in dre_data 
            if d.get('tipo') == 1  # TIPO 1 = RECEITA
        )
    
    def calc_saidas_fluxo_caixa(self, dre_data: List[Dict]) -> Decimal:
        """
        Saídas Fluxo de Caixa db_frete = CALCULATE(SUM(receita_despesa_dbfrete[VALOR_PAGO]),
        'receita_despesa_dbfrete'[TIPO]="Despesa")
        """
        return sum(
            Decimal(str(d.get('valorpago', 0) or 0)) 
            for d in dre_data 
            if d.get('tipo') == 2  # TIPO 2 = DESPESA
        )
    
    def calc_geracao_caixa(self, dre_data: List[Dict]) -> Decimal:
        """
        Geração de Caixa db_frete = [Entradas Fluxo de Caixa db_frete]-[Saídas Fluxo de Caixa db_frete]
        """
        entradas = self.calc_entradas_fluxo_caixa(dre_data)
        saidas = self.calc_saidas_fluxo_caixa(dre_data)
        return entradas - saidas
    
    # =====================================================
    # MEDIDAS DO POWER BI - METAS
    # =====================================================
    
    def calc_target_realizado(self, total_faturado: Decimal, meta: Decimal) -> float:
        """
        target realizado db_frete = DIVIDE([Total_faturado_dbfrete],[Soma de Meta])
        """
        if meta == 0:
            return 0.0
        
        return float(total_faturado / meta)
    
    def calc_target_a_realizar(self, total_faturado: Decimal, meta: Decimal) -> Decimal:
        """
        target a realizar db_frete = [Soma de Meta]-[Total_faturado_dbfrete]
        """
        return meta - total_faturado
    
    # =====================================================
    # MEDIDAS DO POWER BI - OPERACIONAL
    # =====================================================
    
    def calc_total_cargas(self, processos: List[Dict]) -> int:
        """
        Total cargas db_frete = COUNTROWS('controle_processo_dbfrete')
        """
        return len(processos)
    
    def calc_soma_cntr(self, processos: List[Dict]) -> int:
        """
        SOMA_CNTR db_frete = [Total cargas db_frete]-COUNTBLANK('controle_processo_dbfrete'[CONTAINER])
        """
        total = len(processos)
        sem_container = sum(1 for p in processos if not p.get('container'))
        return total - sem_container
    
    def calc_cntr_devolvido(self, processos: List[Dict]) -> int:
        """
        CNTR DEVOLVIDO db_frete = CALCULATE([SOMA_CNTR db_frete],
        'controle_processo_dbfrete'[DESC_POSICAO]="CONTAINER DEVOLVIDO")
        """
        return sum(
            1 for p in processos 
            if p.get('descposicao') == 'CONTAINER DEVOLVIDO' and p.get('container')
        )
    
    def calc_cntr_pendente(self, processos: List[Dict]) -> int:
        """
        CNTR PENDENTE db_frete versão data = CALCULATE([SOMA_CNTR db_frete],
        'controle_processo_dbfrete'[DATA_ENTREGA_CONTAINER]=0)
        """
        return sum(
            1 for p in processos 
            if not p.get('dataentregacontainer') and p.get('container')
        )
    
    def calc_viagens_em_andamento(self, processos: List[Dict]) -> int:
        """
        Viagens em andamento db_frete = CALCULATE(COUNTROWS('controle_processo_dbfrete'),
        'controle_processo_dbfrete'[DESC_POSICAO]="EM TRÂNSITO")
        """
        return sum(1 for p in processos if p.get('descposicao') == 'EM TRÂNSITO')
    
    # =====================================================
    # ANÁLISES PERSONALIZADAS
    # =====================================================
    
    def calc_aging_list(self, titulos: List[Dict], campo_vencimento: str = 'vencimento') -> Dict:
        """
        Calcula o aging list (envelhecimento da dívida).
        
        Returns:
            {
                '0-30': {'quantidade': int, 'valor': Decimal},
                '31-60': {...},
                '61-90': {...},
                '91-180': {...},
                '180+': {...}
            }
        """
        hoje = date.today()
        aging = {
            '0-30': {'quantidade': 0, 'valor': Decimal('0')},
            '31-60': {'quantidade': 0, 'valor': Decimal('0')},
            '61-90': {'quantidade': 0, 'valor': Decimal('0')},
            '91-180': {'quantidade': 0, 'valor': Decimal('0')},
            '180+': {'quantidade': 0, 'valor': Decimal('0')}
        }
        
        for titulo in titulos:
            vencimento_str = titulo.get(campo_vencimento)
            if not vencimento_str:
                continue
            
            # Parse da data
            if isinstance(vencimento_str, str):
                vencimento = datetime.strptime(vencimento_str[:10], '%Y-%m-%d').date()
            else:
                vencimento = vencimento_str
            
            dias_atraso = (hoje - vencimento).days
            
            if dias_atraso < 0:
                continue  # Não vencido
            
            valor = Decimal(str(titulo.get('valor', 0) or titulo.get('saldo', 0) or 0))
            
            if dias_atraso <= 30:
                aging['0-30']['quantidade'] += 1
                aging['0-30']['valor'] += valor
            elif dias_atraso <= 60:
                aging['31-60']['quantidade'] += 1
                aging['31-60']['valor'] += valor
            elif dias_atraso <= 90:
                aging['61-90']['quantidade'] += 1
                aging['61-90']['valor'] += valor
            elif dias_atraso <= 180:
                aging['91-180']['quantidade'] += 1
                aging['91-180']['valor'] += valor
            else:
                aging['180+']['quantidade'] += 1
                aging['180+']['valor'] += valor
        
        return aging
    
    def calc_ranking_clientes(self, titulos: List[Dict], campo_cliente: str = 'cliente', 
                              campo_valor: str = 'valor', top_n: int = 10) -> List[Dict]:
        """
        Calcula o ranking de clientes/fornecedores por valor.
        """
        clientes = defaultdict(lambda: {'quantidade': 0, 'valor': Decimal('0')})
        
        for titulo in titulos:
            cliente = titulo.get(campo_cliente)
            if not cliente:
                continue
            
            valor = Decimal(str(titulo.get(campo_valor, 0) or titulo.get('saldo', 0) or 0))
            clientes[cliente]['quantidade'] += 1
            clientes[cliente]['valor'] += valor
        
        # Ordenar por valor decrescente
        ranking = [
            {'cliente': k, **v} 
            for k, v in sorted(clientes.items(), key=lambda x: x[1]['valor'], reverse=True)
        ]
        
        return ranking[:top_n]
    
    def calc_evolucao_temporal(self, registros: List[Dict], campo_data: str, 
                               campo_valor: str, agrupar_por: str = 'mes') -> List[Dict]:
        """
        Calcula a evolução temporal de um valor.
        
        Args:
            agrupar_por: 'dia', 'semana', 'mes', 'ano'
        """
        evolucao = defaultdict(Decimal)
        
        for registro in registros:
            data_str = registro.get(campo_data)
            if not data_str:
                continue
            
            # Parse da data
            if isinstance(data_str, str):
                data = datetime.strptime(data_str[:10], '%Y-%m-%d').date()
            else:
                data = data_str
            
            # Agrupar
            if agrupar_por == 'dia':
                chave = data.strftime('%Y-%m-%d')
            elif agrupar_por == 'semana':
                chave = data.strftime('%Y-W%U')
            elif agrupar_por == 'mes':
                chave = data.strftime('%Y-%m')
            else:  # ano
                chave = data.strftime('%Y')
            
            valor = Decimal(str(registro.get(campo_valor, 0) or 0))
            evolucao[chave] += valor
        
        # Ordenar cronologicamente
        resultado = [
            {'periodo': k, 'valor': float(v)} 
            for k, v in sorted(evolucao.items())
        ]
        
        return resultado


# Instância global do calculator
finance_calc = FinanceiroCalculator()
