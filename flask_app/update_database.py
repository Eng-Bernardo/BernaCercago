"""
Script para atualização do banco de dados via APIs
Atualiza as tabelas do Supabase com dados das APIs do sistema
"""

import os
import sys
import requests
import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from supabase import create_client, Client

# Carrega variáveis de ambiente
load_dotenv()

# Configurações
SUPABASE_URL = os.environ.get('SUPABASE_URL')
SUPABASE_KEY = os.environ.get('SUPABASE_SERVICE_KEY')
API_AUTH_TOKEN = os.environ.get('DB_FRETE_API_TOKEN')

# URLs das APIs do Sistema
API_BASE_URL = "https://dbfreteapi.dyndns-web.com/gerais/cercargo"
API_ENDPOINTS = {
    'container_bi': f"{API_BASE_URL}/container_bi",
    'dre': f"{API_BASE_URL}/dre",
    'pagar_bi': f"{API_BASE_URL}/pagar",
    'posicao_container_bi': f"{API_BASE_URL}/posicao_container",
    'receber_bi': f"{API_BASE_URL}/receber"
}


class DatabaseUpdater:
    """Classe para gerenciar atualização do banco de dados"""
    
    def __init__(self):
        """Inicializa o cliente Supabase"""
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise ValueError("Variáveis de ambiente SUPABASE_URL e SUPABASE_SERVICE_KEY são obrigatórias")
        
        if not API_AUTH_TOKEN:
            raise ValueError("Variável de ambiente DB_FRETE_API_TOKEN é obrigatória")
        
        # Inicializa o cliente Supabase
        self.supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        
        # Define o schema padrão para cercargo
        self.schema = 'cercargo'
        
        self.results = {
            'success': [],
            'errors': []
        }
    
    def fetch_api_data(self, endpoint: str, table_name: str, start_date: str, end_date: str) -> Optional[List[Dict[str, Any]]]:
        """
        Busca dados da API com parâmetros de data
        
        Args:
            endpoint: URL do endpoint da API
            table_name: Nome da tabela/API
            start_date: Data inicial (formato: YYYY-MM-DD)
            end_date: Data final (formato: YYYY-MM-DD)
            
        Returns:
            Lista de registros ou None em caso de erro
        """
        try:
            print(f"\n[{table_name}] Buscando dados da API...")
            print(f"  Período: {start_date} até {end_date}")
            
            # Parâmetros da requisição (sistema usa 'inicio' e 'fim')
            params = {
                'inicio': start_date,
                'fim': end_date
            }
            
            # Headers com autenticação
            headers = {
                'Authorization': API_AUTH_TOKEN
            }
            
            # Realiza a requisição
            response = requests.get(endpoint, params=params, headers=headers, timeout=300)
            response.raise_for_status()
            
            data = response.json()
            
            # Verifica se retornou dados
            if not data:
                print(f"  ⚠️  Nenhum dado retornado")
                return []
            
            print(f"  ✓ {len(data)} registros obtidos")
            return data
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Erro ao buscar dados da API {table_name}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'fetch',
                'error': error_msg
            })
            return None
        except json.JSONDecodeError as e:
            error_msg = f"Erro ao decodificar JSON da API {table_name}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'fetch',
                'error': error_msg
            })
            return None
    
    def save_json_backup(self, data: List[Dict[str, Any]], table_name: str, timestamp: str) -> Optional[str]:
        """
        Salva backup dos dados em arquivo JSON
        
        Args:
            data: Dados a serem salvos
            table_name: Nome da tabela
            timestamp: Timestamp para o nome do arquivo
            
        Returns:
            Caminho do arquivo salvo ou None em caso de erro
        """
        try:
            backup_dir = os.path.join(os.path.dirname(__file__), 'data', 'backups')
            os.makedirs(backup_dir, exist_ok=True)
            
            filename = f"{table_name}_{timestamp}.json"
            filepath = os.path.join(backup_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2, default=str)
            
            print(f"  ✓ Backup salvo: {filename}")
            return filepath
            
        except Exception as e:
            error_msg = f"Erro ao salvar backup de {table_name}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'backup',
                'error': error_msg
            })
            return None
    
    def _get_table_columns(self, table_name: str) -> List[str]:
        """
        Retorna a lista de colunas válidas para cada tabela
        Baseado no schema do banco de dados
        
        Args:
            table_name: Nome da tabela
            
        Returns:
            Lista de nomes de colunas
        """
        table_columns = {
            'dre': [
                'classe', 'grupo', 'tipo', 'codcc', 'tp', 'conta', 'datapago', 
                'doc', 'nome', 'cpfcnpj', 'contabanco', 'valorpago', 'percentual',
                'idcheque', 'idempresa', 'idtabcc', 'valortitulo', 'nrocontrato',
                'tipoadiantamento', 'codccgrupo', 'grupocodccdesc', 'idtabccgrupo',
                'tpdoc', 'observacao', 'data_importacao'
            ],
            'container_bi': [
                'emissao', 'nome', 'cpfcgc', 'vlrtotal', 'container', 'idcliente',
                'vlrmerc', 'qtd', 'peso', 'doc', 'nroconhec', 'desctpservico',
                'nroprocessoexportacao', 'data_importacao'
            ],
            'pagar_bi': [
                'sel', 'idempresa', 'tp', 'tpdoc', 'tpformapagto', 'senat', 'fantasia',
                'idtitulo', 'idcobranca', 'idvenctitulo', 'doc', 'vencimento', 'datapag',
                'pago', 'idconta', 'emissao', 'obs', 'referencia', 'tplanc', 'idbaixadoc',
                'prevjuros', 'valor', 'valorpago', 'juros', 'prevoutrasdesp', 'outrasdesp',
                'saldo', 'tipolanc', 'data', 'idcliente', 'inativo', 'cliente', 'telefone',
                'conta', 'vlrinss', 'vlrirrf', 'conferido', 'enderecocob', 'idoperacao',
                'qtdparcelas', 'codigobarraspagto', 'cnpjcliente', 'endereco', 'nroend',
                'cidade', 'uf', 'cep', 'bancoobscliente', 'agenciacliente', 'contacliente',
                'clientefantasia', 'csll', 'descstatus', 'piscofins', 'resumoplanocontas',
                'statusinterno', 'bancocliente', 'cadastro', 'condutorcontrato', 'conferir',
                'idcontrato', 'login', 'nrocontrato', 'pixcliente', 'placacontrato',
                'desconto', 'docreferenciapagto', 'dtdesconto', 'tipocontacliente',
                'datastatusinterno', 'destino', 'loginstatusinterno', 'obsstatus', 'origem',
                'data_importacao'
            ],
            'posicao_container_bi': [
                'doc', 'idempresa', 'tomacgc', 'idcliente', 'vlrtotal', 'idconhecimento',
                'idconhecexportacao', 'remenome', 'destnome', 'pagador', 'pagadorcgc',
                'remecgc', 'destcgc', 'emissao', 'pos', 'poscte', 'porto', 'container',
                'reserva', 'tara', 'lacre', 'genset', 'di', 'referencia', 'valorcasco',
                'processo', 'agendamento', 'horainicio', 'horatermino', 'despachante',
                'navio', 'nrocontrato', 'nroprocesso', 'proprietario', 'propcgc',
                'condutorman', 'condcgc', 'emissaocontrato', 'saldocontrato', 'totalliquido',
                'nromanifesto', 'descposicao', 'desctpservico', 'emissaomanifesto',
                'cadastroprocesso', 'dataentrega', 'descpago', 'emissaofat',
                'nroconhec', 'nrofatura', 'obsentrega', 'pago', 'titulopago', 'vencimentofat',
                'cadastrobaixa', 'dataagendamentodevolucaocontainer', 'dataentregacontainer',
                'datapag', 'destino', 'loginagendamentodevolucaocontainer', 'loginbaixa',
                'origem', 'pix', 'horafimagendamentodevolucao', 'horainicioagendamentodevolucao',
                'data_importacao'
            ],
            'receber_bi': [
                'idtitulo', 'doc', 'ndoc', 'emissao', 'vencimento', 'idcobranca', 'datapag',
                'idconta', 'idbaixadoc', 'idcondpag', 'valorpago', 'juros', 'outrasdesp',
                'prevjuros', 'prevoutrasdesp', 'impresso', 'idtabcc', 'vlrinss',
                'senat', 'valor', 'pago', 'idvenctitulo', 'saldo', 'data', 'idempresa',
                'idcliente', 'dias', 'cpfcgc', 'cliente', 'idcidade', 'especiedoc', 'aceite',
                'carteira', 'descconta', 'variacao', 'numerobanco', 'codigocobranca',
                'contaagencia', 'valormora', 'diasparacartorio', 'valormulta',
                'contaagenciadig', 'contanumero', 'contanumerodig', 'codigotransmissao',
                'convenio', 'cobranca', 'remessa', 'nossonumerodig', 'nossonumero',
                'idboleto', 'status', 'naofactoring', 'cidade', 'uf', 'endereco', 'numero',
                'bairro', 'complemento', 'cep', 'numeroendereco', 'anotacao', 'boleto',
                'empcnpj', 'empnome', 'empendcob', 'empcomplcob',
                'empbairrocob', 'empcidcob', 'empufcob', 'empcepcob', 'empnumerocob',
                'empemail', 'empfone', 'registrada', 'naoboleto', 'cnab', 'idcontaboleto',
                'idvendedor', 'localpgto', 'fj', 'referencia', 'linhadigitavel', 'diaspag',
                'login', 'direscritamasc2', 'idcobrancacliente', 'obsaviso',
                'prazovencimento', 'diasparanegativacao', 'valordesconto', 'idoperacao',
                'idatividade', 'boletohibrido', 'clientefantasia', 'contaliquidacao',
                'contatofatura', 'ctesresumo', 'dataremessa', 'databaixa',
                'diasparapagto', 'enviadoemail', 'enviadowhats',
                'fantasia', 'iss', 'loginliquidacao', 'numerofaturapadraocliente',
                'prazopagtodias', 'qtdcte', 'remessagerada', 'rginsc', 
                'telefone', 'versaolayout', 'abatimento', 'desconto', 'dtdesconto',
                'ib', 'negativaautor', 'negativaobs', 'negativaperdida', 'obs',
                'planocontas', 'riscosacado', 'vendedor', 'vlrirrf', 'data_importacao'
            ]
        }
        
        return table_columns.get(table_name, [])
    
    def _sanitize_value(self, key: str, value: Any, table_name: str) -> Any:
        """
        Sanitiza valores baseado no tipo esperado pela coluna
        
        Args:
            key: Nome da coluna (já em lowercase)
            value: Valor a ser sanitizado
            table_name: Nome da tabela
            
        Returns:
            Valor sanitizado
        """
        # Campos que devem ser inteiros
        integer_fields = {
            'receber_bi': ['remessa', 'idtitulo', 'ndoc', 'idcobranca', 'idcondpag', 'idtabcc', 
                          'idvenctitulo', 'idempresa', 'idcliente', 'dias', 'idcidade', 
                          'diasparacartorio', 'idboleto', 'status', 'cnab', 'idcontaboleto',
                          'idvendedor', 'diaspag', 'idcobrancacliente', 'prazovencimento',
                          'diasparanegativacao', 'idoperacao', 'idatividade', 'diasparapagto',
                          'prazopagtosdias', 'prazopagtodias', 'qtdcte', 'versaolayout'],
            'dre': ['tipo', 'idcheque', 'idempresa', 'idtabcc', 'nrocontrato', 'idtabccgrupo'],
            'pagar_bi': ['idempresa', 'tipolanc', 'tplanc', 'idtitulo', 'idcobranca', 'idvenctitulo',
                        'idconta', 'idbaixadoc', 'idcliente', 'idoperacao', 'qtdparcelas', 
                        'nrocontrato', 'idvendedor', 'idatividade', 'idcontrato'],
            'container_bi': ['container', 'idcliente', 'qtd', 'nroconhec'],
            'posicao_container_bi': ['idempresa', 'idcliente', 'idconhecimento', 'idconhecexportacao',
                                     'nrocontrato', 'nromanifesto', 'qtd', 'idcontrato', 'nrocontratocte',
                                     'nroconhec', 'nrofatura']
        }
        
        # Campos NUMERIC que devem aceitar decimais mas não strings
        numeric_fields = {
            'receber_bi': ['valor', 'valorpago', 'juros', 'outrasdesp', 'prevjuros', 'prevoutrasdesp',
                          'vlrinss', 'senat', 'saldo', 'valormora', 'valormulta', 'valordesconto',
                          'iss', 'abatimento', 'desconto', 'vlrirrf'],
            'pagar_bi': ['valor', 'valorpago', 'juros', 'outrasdesp', 'prevjuros', 'prevoutrasdesp',
                        'saldo', 'vlrinss', 'vlrirrf', 'csll', 'piscofins', 'desconto'],
            'dre': ['valorpago', 'percentual', 'valortitulo'],
            'container_bi': ['vlrtotal', 'vlrmerc', 'peso'],
            'posicao_container_bi': ['vlrtotal', 'valorcasco', 'saldocontrato', 'totalliquido']
        }
        
        # Verifica se o campo deve ser inteiro
        if table_name in integer_fields and key in integer_fields[table_name]:
            # Se for string não numérica, retorna None
            if isinstance(value, str):
                # Remove espaços
                value = value.strip()
                # Se for vazio ou não numérico, retorna None
                if not value or not value.replace('-', '').isdigit():
                    return None
                # Converte para inteiro
                try:
                    return int(value)
                except (ValueError, TypeError):
                    return None
            # Se for None ou já for número, retorna como está
            return value
        
        # Verifica se o campo deve ser NUMERIC (aceita decimais)
        if table_name in numeric_fields and key in numeric_fields[table_name]:
            if isinstance(value, str):
                value = value.strip()
                # Se for vazio ou não for número válido, retorna None
                if not value:
                    return None
                # Verifica se é um número válido (int ou float)
                try:
                    return float(value)
                except (ValueError, TypeError):
                    return None
            # Se for None ou já for número, retorna como está
            return value
        
        # Retorna o valor sem modificação
        return value
    
    def _convert_camel_to_snake(self, camel_str: str) -> str:
        """
        Converte string de camelCase para snake_case (sem underscores)
        Para manter compatibilidade com o schema do banco que usa lowercase sem separadores
        
        Args:
            camel_str: String em camelCase
            
        Returns:
            String em lowercase
        """
        # Simplesmente converte tudo para lowercase, sem adicionar underscores
        return camel_str.lower()
    
    def _deduplicate_records(self, data: List[Dict[str, Any]], table_name: str) -> List[Dict[str, Any]]:
        """
        Remove registros duplicados baseado nas chaves únicas da tabela
        
        Args:
            data: Dados a serem processados
            table_name: Nome da tabela
            
        Returns:
            Dados sem duplicatas
        """
        # Define as chaves únicas para cada tabela
        unique_keys = {
            'posicao_container_bi': ('idconhecimento', 'emissao'),
            # Outras tabelas não têm constraints UNIQUE compostas
        }
        
        if table_name not in unique_keys:
            return data
        
        keys = unique_keys[table_name]
        seen = set()
        deduplicated = []
        duplicates_count = 0
        
        for record in data:
            # Cria uma tupla com os valores das chaves únicas
            key_values = tuple(record.get(k) for k in keys)
            
            if key_values not in seen:
                seen.add(key_values)
                deduplicated.append(record)
            else:
                duplicates_count += 1
        
        if duplicates_count > 0:
            print(f"  ⚠️  Removidas {duplicates_count} duplicatas (chave: {', '.join(keys)})")
        
        return deduplicated
    
    def prepare_data_for_insert(self, data: List[Dict[str, Any]], table_name: str) -> List[Dict[str, Any]]:
        """
        Prepara os dados para inserção no Supabase
        Remove campos desnecessários, converte camelCase para lowercase e adiciona data_importacao
        Filtra apenas colunas válidas da tabela e sanitiza valores
        
        Args:
            data: Dados originais da API
            table_name: Nome da tabela
            
        Returns:
            Dados preparados para inserção
        """
        prepared_data = []
        valid_columns = self._get_table_columns(table_name)
        
        # Campos extras encontrados (para debug)
        extra_fields_found = set()
        
        for record in data:
            # Cria novo registro com campos convertidos para lowercase
            prepared_record = {}
            
            for key, value in record.items():
                # Converte o nome do campo para lowercase
                lower_key = self._convert_camel_to_snake(key)
                
                # Verifica se a coluna é válida para a tabela
                if lower_key in valid_columns:
                    # Sanitiza o valor baseado no tipo esperado
                    sanitized_value = self._sanitize_value(lower_key, value, table_name)
                    prepared_record[lower_key] = sanitized_value
                else:
                    # Registra campos extras para debug
                    extra_fields_found.add(key)
            
            # Remove campos que não devem ser inseridos
            if 'id' in prepared_record:
                del prepared_record['id']
            
            # Adiciona data de importação
            prepared_record['data_importacao'] = datetime.now().isoformat()
            
            prepared_data.append(prepared_record)
        
        # Remove duplicatas se necessário
        prepared_data = self._deduplicate_records(prepared_data, table_name)
        
        # Debug: mostra exemplo de conversão e campos ignorados
        if prepared_data and len(prepared_data) > 0:
            fields_mapped = len([k for k in prepared_data[0].keys() if k != 'data_importacao'])
            print(f"  ✓ {fields_mapped}/{len(valid_columns)} campos mapeados da API para o banco")
            if extra_fields_found:
                print(f"  ⓘ Campos extras ignorados (não existem no banco): {', '.join(sorted(extra_fields_found))}")
        
        return prepared_data
    
    def clear_table_data(self, table_name: str, start_date: str, end_date: str) -> bool:
        """
        Remove dados antigos da tabela no período especificado
        
        Args:
            table_name: Nome da tabela
            start_date: Data inicial
            end_date: Data final
            
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            print(f"\n[{table_name}] Removendo dados antigos do período...")
            
            # Define o campo de data baseado na tabela
            date_field = self._get_date_field(table_name)
            
            # Remove registros do período usando schema cercargo
            result = self.supabase.schema(self.schema).table(table_name).delete().gte(
                date_field, start_date
            ).lte(
                date_field, end_date
            ).execute()
            
            print(f"  ✓ Dados antigos removidos")
            return True
            
        except Exception as e:
            error_msg = f"Erro ao limpar dados de {table_name}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'clear',
                'error': error_msg
            })
            return False
    
    def _get_date_field(self, table_name: str) -> str:
        """Retorna o campo de data principal para cada tabela"""
        date_fields = {
            'container_bi': 'emissao',
            'dre': 'datapago',
            'pagar_bi': 'emissao',
            'posicao_container_bi': 'emissao',
            'receber_bi': 'emissao'
        }
        return date_fields.get(table_name, 'data_importacao')
    
    def insert_data_to_supabase(self, data: List[Dict[str, Any]], table_name: str, batch_size: int = 1000) -> bool:
        """
        Insere dados no Supabase em lotes
        
        Args:
            data: Dados a serem inseridos
            table_name: Nome da tabela
            batch_size: Tamanho do lote para inserção
            
        Returns:
            True se sucesso, False caso contrário
        """
        try:
            if not data:
                print(f"\n[{table_name}] Nenhum dado para inserir")
                return True
            
            print(f"\n[{table_name}] Inserindo dados no Supabase...")
            
            # Prepara os dados
            prepared_data = self.prepare_data_for_insert(data, table_name)
            total_records = len(prepared_data)
            
            # Insere em lotes usando schema cercargo
            inserted_count = 0
            for i in range(0, total_records, batch_size):
                batch = prepared_data[i:i + batch_size]
                
                try:
                    # Para posicao_container_bi, usa upsert devido à constraint UNIQUE
                    if table_name == 'posicao_container_bi':
                        result = self.supabase.schema(self.schema).table(table_name).upsert(
                            batch, 
                            on_conflict='idconhecimento,emissao'
                        ).execute()
                    else:
                        result = self.supabase.schema(self.schema).table(table_name).insert(batch).execute()
                    
                    inserted_count += len(batch)
                    print(f"  Progresso: {inserted_count}/{total_records} registros")
                    
                except Exception as e:
                    error_msg = f"Erro ao inserir lote {i//batch_size + 1}: {str(e)}"
                    print(f"  ✗ {error_msg}")
                    self.results['errors'].append({
                        'table': table_name,
                        'operation': 'insert',
                        'batch': i//batch_size + 1,
                        'error': error_msg
                    })
                    continue
            
            print(f"  ✓ {inserted_count} registros inseridos com sucesso")
            self.results['success'].append({
                'table': table_name,
                'records': inserted_count
            })
            return True
            
        except Exception as e:
            error_msg = f"Erro ao inserir dados em {table_name}: {str(e)}"
            print(f"  ✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'insert',
                'error': error_msg
            })
            return False
    
    def update_table(self, table_name: str, start_date: str, end_date: str, 
                    clear_old_data: bool = True, save_backup: bool = True) -> bool:
        """
        Atualiza uma tabela específica
        
        Args:
            table_name: Nome da tabela
            start_date: Data inicial (formato: YYYY-MM-DD)
            end_date: Data final (formato: YYYY-MM-DD)
            clear_old_data: Se True, remove dados antigos antes de inserir
            save_backup: Se True, salva backup dos dados em JSON
            
        Returns:
            True se sucesso, False caso contrário
        """
        print(f"\n{'='*60}")
        print(f"Atualizando tabela: {table_name}")
        print(f"{'='*60}")
        
        # Busca dados da API
        endpoint = API_ENDPOINTS.get(table_name)
        if not endpoint:
            error_msg = f"Endpoint não encontrado para tabela {table_name}"
            print(f"✗ {error_msg}")
            self.results['errors'].append({
                'table': table_name,
                'operation': 'config',
                'error': error_msg
            })
            return False
        
        data = self.fetch_api_data(endpoint, table_name, start_date, end_date)
        if data is None:
            return False
        
        if not data:
            print(f"✓ Tabela {table_name} - Nenhum dado para atualizar")
            return True
        
        # Salva backup se solicitado
        if save_backup:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            self.save_json_backup(data, table_name, timestamp)
        
        # Remove dados antigos se solicitado
        if clear_old_data:
            self.clear_table_data(table_name, start_date, end_date)
        
        # Insere novos dados
        success = self.insert_data_to_supabase(data, table_name)
        
        return success
    
    def update_all_tables(self, start_date: str, end_date: str, 
                         clear_old_data: bool = True, save_backup: bool = True) -> Dict[str, Any]:
        """
        Atualiza todas as tabelas
        
        Args:
            start_date: Data inicial (formato: YYYY-MM-DD)
            end_date: Data final (formato: YYYY-MM-DD)
            clear_old_data: Se True, remove dados antigos antes de inserir
            save_backup: Se True, salva backup dos dados em JSON
            
        Returns:
            Dicionário com resultados da atualização
        """
        print("\n" + "="*60)
        print("INICIANDO ATUALIZAÇÃO DE TODAS AS TABELAS")
        print("="*60)
        print(f"Período: {start_date} até {end_date}")
        print(f"Limpar dados antigos: {clear_old_data}")
        print(f"Salvar backup: {save_backup}")
        
        start_time = datetime.now()
        
        # Atualiza cada tabela
        for table_name in API_ENDPOINTS.keys():
            self.update_table(table_name, start_date, end_date, clear_old_data, save_backup)
        
        end_time = datetime.now()
        duration = end_time - start_time
        
        # Resumo final
        print("\n" + "="*60)
        print("RESUMO DA ATUALIZAÇÃO")
        print("="*60)
        print(f"Tempo total: {duration}")
        print(f"\nTabelas atualizadas com sucesso: {len(self.results['success'])}")
        for item in self.results['success']:
            print(f"  • {item['table']}: {item['records']} registros")
        
        if self.results['errors']:
            print(f"\nErros encontrados: {len(self.results['errors'])}")
            for error in self.results['errors']:
                print(f"  • {error['table']} ({error['operation']}): {error['error']}")
        else:
            print("\n✓ Nenhum erro encontrado")
        
        return self.results


def main():
    """Função principal para execução via linha de comando"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Atualiza banco de dados via APIs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  
  # Atualizar últimos 3 meses (padrão)
  python update_database.py
  
  # Atualizar período específico
  python update_database.py --start-date 2024-01-01 --end-date 2024-12-31
  
  # Atualizar tabela específica
  python update_database.py --table dre --start-date 2024-01-01
  
  # Atualizar sem limpar dados antigos
  python update_database.py --no-clear
  
  # Atualizar sem salvar backup
  python update_database.py --no-backup
        """
    )
    
    parser.add_argument(
        '--start-date',
        type=str,
        help='Data inicial (formato: YYYY-MM-DD). Padrão: 3 meses atrás'
    )
    
    parser.add_argument(
        '--end-date',
        type=str,
        help='Data final (formato: YYYY-MM-DD). Padrão: hoje'
    )
    
    parser.add_argument(
        '--table',
        type=str,
        choices=list(API_ENDPOINTS.keys()),
        help='Atualizar apenas uma tabela específica'
    )
    
    parser.add_argument(
        '--no-clear',
        action='store_true',
        help='Não remover dados antigos antes de inserir'
    )
    
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Não salvar backup dos dados em JSON'
    )
    
    args = parser.parse_args()
    
    # Define datas
    end_date = args.end_date or datetime.now().strftime('%Y-%m-%d')
    
    if args.start_date:
        start_date = args.start_date
    else:
        # Padrão: 3 meses atrás
        start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
    
    # Valida datas
    try:
        datetime.strptime(start_date, '%Y-%m-%d')
        datetime.strptime(end_date, '%Y-%m-%d')
    except ValueError:
        print("✗ Erro: Datas devem estar no formato YYYY-MM-DD")
        sys.exit(1)
    
    # Cria updater
    try:
        updater = DatabaseUpdater()
    except ValueError as e:
        print(f"✗ Erro de configuração: {e}")
        sys.exit(1)
    
    # Executa atualização
    try:
        if args.table:
            # Atualiza apenas uma tabela
            success = updater.update_table(
                args.table,
                start_date,
                end_date,
                clear_old_data=not args.no_clear,
                save_backup=not args.no_backup
            )
            sys.exit(0 if success else 1)
        else:
            # Atualiza todas as tabelas
            results = updater.update_all_tables(
                start_date,
                end_date,
                clear_old_data=not args.no_clear,
                save_backup=not args.no_backup
            )
            sys.exit(0 if not results['errors'] else 1)
    
    except KeyboardInterrupt:
        print("\n\n✗ Operação cancelada pelo usuário")
        sys.exit(130)
    except Exception as e:
        print(f"\n✗ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
