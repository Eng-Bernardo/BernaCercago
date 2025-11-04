"""Cliente Supabase para consultas ao banco de dados."""

import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, date
import requests

# Configurar logger
logger = logging.getLogger(__name__)


class SupabaseClient:
    """Cliente para interagir com o Supabase."""
    
    def __init__(self, schema: str = "cercargo"):
        self.url = os.environ.get('SUPABASE_URL')
        self.key = os.environ.get('SUPABASE_SECRET_KEY')
        self.schema = schema
        
        if not self.url or not self.key:
            raise ValueError("SUPABASE_URL e SUPABASE_SECRET_KEY devem estar configurados")
        
        self.headers = {
            'apikey': self.key,
            'Authorization': f'Bearer {self.key}',
            'Content-Type': 'application/json',
            'Prefer': 'return=representation',
            'Accept-Profile': schema  # Define o schema para leitura
        }
    
    def _make_request(self, method: str, endpoint: str, params: Optional[Dict] = None, data: Optional[Dict] = None) -> Dict:
        """Faz uma requisição ao Supabase."""
        url = f"{self.url}/rest/v1/{endpoint}"
        
        # Headers específicos para esta requisição
        headers = self.headers.copy()
        
        # Para operações de escrita, também precisamos do Content-Profile
        if method in ['POST', 'PATCH', 'DELETE']:
            headers['Content-Profile'] = self.schema
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Erro na requisição Supabase: {e}")
            raise
    
    def query(self, table: str, select: str = "*", filters: Optional[Dict] = None, 
              order: Optional[str] = None, limit: Optional[int] = None) -> List[Dict]:
        """
        Consulta uma tabela do Supabase.
        
        Args:
            table: Nome da tabela (sem schema, será usado o schema configurado)
            select: Campos a selecionar (padrão: "*")
            filters: Dicionário com filtros (ex: {"status": "eq.ativo"})
            order: Campo para ordenar (ex: "created_at.desc")
            limit: Limite de registros
        
        Returns:
            Lista de registros
        """
        params = {'select': select}
        
        if filters:
            params.update(filters)
        
        if order:
            params['order'] = order
        
        if limit:
            params['limit'] = limit
        
        return self._make_request('GET', table, params=params)

    def select(
        self,
        table: str,
        select: str = "*",
        filters: Optional[Dict] = None,
        order: Optional[str] = None,
        limit: Optional[int] = None,
        **kwargs
    ) -> List[Dict]:
        """Alias de compatibilidade para :meth:`query`.

        Aceita os mesmos parâmetros de ``query`` e também extrai filtros
        opcionais passados via ``kwargs`` (ex.: ``status="eq.ativo"``).
        """
        combined_filters: Dict[str, Any] = {}

        if filters:
            combined_filters.update(filters)

        for chave, valor in kwargs.items():
            if chave in {"order", "limit", "select"}:
                continue
            if valor is not None:
                combined_filters[chave] = valor

        return self.query(
            table=table,
            select=select,
            filters=combined_filters or None,
            order=order or kwargs.get("order"),
            limit=limit or kwargs.get("limit")
        )
    
    def insert(self, table: str, data: Dict) -> Dict:
        """Insere um registro na tabela."""
        return self._make_request('POST', table, data=data)
    
    def update(self, table: str, data: Dict, filters: Dict) -> List[Dict]:
        """Atualiza registros na tabela."""
        return self._make_request('PATCH', table, params=filters, data=data)
    
    def delete(self, table: str, filters: Dict) -> List[Dict]:
        """Deleta registros da tabela."""
        return self._make_request('DELETE', table, params=filters)
    
    def rpc(self, function_name: str, params: Optional[Dict] = None) -> Any:
        """Chama uma função RPC no Supabase."""
        return self._make_request('POST', f'rpc/{function_name}', data=params or {})


def get_supabase_client() -> SupabaseClient:
    """Retorna uma instância do cliente Supabase."""
    return SupabaseClient()
