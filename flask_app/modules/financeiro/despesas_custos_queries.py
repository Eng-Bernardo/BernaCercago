"""
Funções e cálculos avançados para a tela de Despesas & Custos.

Objetivo: transformar os dados da tabela `cercargo.dre` em indicadores acionáveis,
mostrando a composição de gastos, tendências e centros de custo prioritários.

Fontes primárias:
- dre: base completa de receitas, custos e despesas
- container_bi: faturamento realizado (para cálculo de % sobre receita)
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, Optional, Sequence, Tuple
import logging
import unicodedata

from flask_app.utils.supabase_client import SupabaseClient

logger = logging.getLogger(__name__)

MESES_PT = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
}

MESES_CURTOS = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez"
}

CENTRO_LABELS = {
    "operacional": "Operacional",
    "administrativo": "Administrativo",
    "comercial": "Comercial",
    "manutencao": "Manutenção",
    "outros": "Outros"
}

CUSTO_KEYWORDS = (
    "CUSTO", "AGREG", "TERC", "TERCE", "FROTA", "COMBUST", "PEDAG",
    "MANUT", "LOGIST", "OPERACIONAL", "VIAGEM", "TRANSP", "CONTRAT"
)

DESPESA_KEYWORDS = (
    "DESPESA", "IMPOST", "ADM", "ADMIN", "COMERCIAL", "MARK", "TI",
    "RH", "FOLHA", "BENEF", "LICEN", "CONTR", "JURID", "FINAN"
)

NATUREZA_FIXO_KEYWORDS = (
    "ALUG", "SEGURO", "LOCAC", "ASSINAT", "LICEN", "SALAR", "FOLHA",
    "BENEF", "HONOR", "SERV", "SOFT", "TELEF", "INTERNET", "ENERG",
    "AGUA", "LIMPE", "MANUT PREDIAL"
)

NATUREZA_VARIAVEL_KEYWORDS = (
    "COMBUST", "PEDAG", "FRETE", "BONUS", "COMISS", "TERC", "AGREG",
    "IMPOST", "TAXA", "KM", "DIARIA", "DESCARG"
)


def _normalize_text(value: Optional[str]) -> str:
    """Remove acentuação e converte para upper case para facilitar buscas."""
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).upper()


def _classificar_gasto(
    categoria: Optional[str],
    classe: Optional[str],
    conta: Optional[str],
    codccgrupo: Optional[str],
    tipo_sistema: Optional[int]
) -> Tuple[str, str]:
    """Determina se o gasto é custo ou despesa e se tem natureza fixa/variável."""
    referencia = " ".join(filter(None, [categoria, classe, conta, codccgrupo]))
    texto = _normalize_text(referencia)

    if tipo_sistema == 1:
        return "receitas", "variaveis"

    tipo_label = "despesas"
    if "CUSTO" in texto or any(keyword in texto for keyword in CUSTO_KEYWORDS):
        tipo_label = "custos"
    elif any(keyword in texto for keyword in DESPESA_KEYWORDS):
        tipo_label = "despesas"
    elif tipo_sistema == 2:
        tipo_label = "despesas"
    elif any(keyword in texto for keyword in ("FROTA", "AGREG", "MANUT", "OPERAC")):
        tipo_label = "custos"

    natureza_label = "variaveis" if tipo_label == "custos" else "fixos"
    if any(keyword in texto for keyword in NATUREZA_VARIAVEL_KEYWORDS):
        natureza_label = "variaveis"
    if any(keyword in texto for keyword in NATUREZA_FIXO_KEYWORDS):
        natureza_label = "fixos"

    return tipo_label, natureza_label


def _inferir_centro(
    categoria: Optional[str],
    classe: Optional[str],
    conta: Optional[str],
    codccgrupo: Optional[str]
) -> str:
    """Atribui o gasto a um centro macro (operacional, administrativo etc.)."""
    texto = _normalize_text(" ".join(filter(None, [categoria, classe, conta, codccgrupo])))

    if any(keyword in texto for keyword in ("MANUT", "OFICIN", "FROTA", "GARAGEM", "VEIC")):
        return "manutencao"
    if any(keyword in texto for keyword in ("COMERCIAL", "VENDA", "MARK", "CLIENT")):
        return "comercial"
    if any(keyword in texto for keyword in ("ADMIN", "FINAN", "DIRETOR", "GESTAO", "ESCRIT")):
        return "administrativo"
    return "operacional"


def _formatar_periodo(ano: int, mes_inicio: int, mes_fim: int) -> str:
    if mes_inicio == mes_fim:
        return f"{MESES_PT.get(mes_inicio, 'Mês')}/{ano}"
    return f"{MESES_CURTOS.get(mes_inicio, 'Ini')} - {MESES_CURTOS.get(mes_fim, 'Fim')}/{ano}"


def _format_currency(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _preparar_dataset_pizza(
    categorias: Dict[str, Dict[str, Any]],
    tipo: str,
    total_tipo: float
) -> Sequence[Dict[str, Any]]:
    itens = [
        {
            "label": categoria,
            "valor": round(dados["valor"], 2),
            "percentual": round(dados["valor"] / total_tipo * 100, 2) if total_tipo > 0 else 0
        }
        for categoria, dados in categorias.items()
        if dados["tipo"] == tipo and dados["valor"] > 0
    ]

    itens.sort(key=lambda item: item["valor"], reverse=True)

    if len(itens) > 6:
        outros_valor = sum(item["valor"] for item in itens[5:])
        outros_percent = sum(item["percentual"] for item in itens[5:])
        itens = itens[:5]
        itens.append({"label": "Outros", "valor": round(outros_valor, 2), "percentual": round(outros_percent, 2)})

    return itens


def _gerar_insight(
    total_gastos: float,
    perc_sobre_receita: float,
    top_categorias: Sequence[Dict[str, Any]],
    centros: Sequence[Dict[str, Any]],
    natureza_resumo: Dict[str, Dict[str, float]]
) -> str:
    if total_gastos <= 0:
        return "Nenhuma despesa encontrada para o período selecionado."

    mensagens = []
    if top_categorias:
        principal = top_categorias[0]
        mensagens.append(
            f"{principal['categoria']} concentra {principal['percentual']:.1f}% dos gastos ({_format_currency(principal['valor'])})."
        )

    if perc_sobre_receita > 0:
        mensagens.append(f"Os gastos representam {perc_sobre_receita:.1f}% da receita do período.")

    perc_fixos = natureza_resumo.get("fixos", {}).get("percentual", 0)
    perc_variaveis = natureza_resumo.get("variaveis", {}).get("percentual", 0)
    if perc_variaveis > perc_fixos + 5:
        mensagens.append("Predominam gastos variáveis, sugerindo revisão das operações e contratos variáveis.")
    elif perc_fixos > perc_variaveis + 5:
        mensagens.append("Os gastos fixos lideram; avalie renegociações de despesas recorrentes e folha.")

    if centros:
        centro = centros[0]
        mensagens.append(
            f"O centro de custo {centro['centro']} responde por {centro['percentual']:.1f}% do total consolidado."
        )

    return " ".join(mensagens)


def calcular_despesas_custos(
    ano: int,
    mes_inicial: Optional[int] = None,
    mes_final: Optional[int] = None,
    tipos: Optional[Sequence[str]] = None,
    naturezas: Optional[Sequence[str]] = None,
    centros: Optional[Sequence[str]] = None,
    valor_min: Optional[float] = None,
    valor_max: Optional[float] = None
) -> Dict[str, Any]:
    """Calcula KPIs, séries históricas e composições da página Despesas & Custos."""
    mes_inicio = mes_inicial or 1
    mes_fim = mes_final or 12
    if mes_inicio > mes_fim:
        mes_inicio, mes_fim = mes_fim, mes_inicio

    tipo_filters = {t for t in (tipos or []) if t in {"custos", "despesas"}}
    natureza_filters = {n for n in (naturezas or []) if n in {"fixos", "variaveis"}}
    centros_filters = {c for c in (centros or []) if c in CENTRO_LABELS}

    valor_min_f = float(valor_min) if valor_min is not None else None
    valor_max_f = float(valor_max) if valor_max is not None else None

    try:
        supabase = SupabaseClient(schema="cercargo")
        dre_data = supabase.query(
            table="dre",
            select="datapago,valorpago,classe,conta,grupocodccdesc,codccgrupo,tipo",
            filters={}
        )
        container_data = supabase.query(
            table="container_bi",
            select="emissao,vlrtotal",
            filters={}
        )

        total_custos = 0.0
        total_despesas = 0.0
        natureza_totais: Dict[str, float] = defaultdict(float)
        centros_totais: Dict[str, float] = defaultdict(float)
        por_categoria: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"valor": 0.0, "tipo": "despesas", "natureza": "fixos"})
        por_mes: Dict[int, Dict[str, float]] = defaultdict(lambda: {"custos": 0.0, "despesas": 0.0})
        registros_processados = 0

        for registro in dre_data:
            data_pago = registro.get("datapago")
            if not data_pago:
                continue

            if isinstance(data_pago, str):
                try:
                    ano_reg = int(data_pago[:4])
                    mes_reg = int(data_pago[5:7])
                except (TypeError, ValueError):
                    continue
            else:
                ano_reg = data_pago.year
                mes_reg = data_pago.month

            if ano_reg != ano or mes_reg < mes_inicio or mes_reg > mes_fim:
                continue

            valor = registro.get("valorpago")
            try:
                valor_float = float(valor or 0)
            except (TypeError, ValueError):
                continue

            valor_abs = abs(valor_float)
            if valor_abs <= 0:
                continue

            if valor_min_f is not None and valor_abs < valor_min_f:
                continue
            if valor_max_f is not None and valor_abs > valor_max_f:
                continue

            categoria = registro.get("grupocodccdesc")
            classe = registro.get("classe")
            conta = registro.get("conta")
            codccgrupo = registro.get("codccgrupo")
            tipo_sistema = registro.get("tipo")

            tipo_label, natureza_label = _classificar_gasto(categoria, classe, conta, codccgrupo, tipo_sistema)
            if tipo_label == "receitas":
                continue

            if tipo_filters and tipo_label not in tipo_filters:
                continue
            if natureza_filters and natureza_label not in natureza_filters:
                continue

            centro_slug = _inferir_centro(categoria, classe, conta, codccgrupo)
            if centros_filters and centro_slug not in centros_filters:
                continue

            registros_processados += 1

            if tipo_label == "custos":
                total_custos += valor_abs
            else:
                total_despesas += valor_abs

            natureza_totais[natureza_label] += valor_abs
            centros_totais[centro_slug] += valor_abs
            por_mes[mes_reg][tipo_label] += valor_abs

            chave = categoria or classe or conta or "Outros"
            item = por_categoria[chave]
            item["valor"] += valor_abs
            item["tipo"] = tipo_label
            item["natureza"] = natureza_label

        receita_total = 0.0
        receita_por_mes: Dict[int, float] = defaultdict(float)
        for registro in container_data:
            emissao = registro.get("emissao")
            if not emissao:
                continue

            if isinstance(emissao, str):
                try:
                    ano_reg = int(emissao[:4])
                    mes_reg = int(emissao[5:7])
                except (TypeError, ValueError):
                    continue
            else:
                ano_reg = emissao.year
                mes_reg = emissao.month

            if ano_reg != ano or mes_reg < mes_inicio or mes_reg > mes_fim:
                continue

            valor = registro.get("vlrtotal")
            try:
                valor_float = float(valor or 0)
            except (TypeError, ValueError):
                continue

            receita_total += valor_float
            receita_por_mes[mes_reg] += valor_float

        total_gastos = total_custos + total_despesas
        perc_sobre_receita = (total_gastos / receita_total * 100) if receita_total > 0 else 0.0
        margem_percentual = ((receita_total - total_gastos) / receita_total * 100) if receita_total > 0 else 0.0
        periodo_label = _formatar_periodo(ano, mes_inicio, mes_fim)

        categoria_breakdown = []
        for categoria, dados in por_categoria.items():
            valor = dados["valor"]
            if valor <= 0:
                continue
            percentual_total = (valor / total_gastos * 100) if total_gastos > 0 else 0.0
            categoria_breakdown.append({
                "categoria": categoria,
                "valor": round(valor, 2),
                "tipo": dados["tipo"],
                "natureza": dados["natureza"],
                "percentual": round(percentual_total, 2)
            })

        categoria_breakdown.sort(key=lambda item: item["valor"], reverse=True)
        top_categorias = categoria_breakdown[:10]

        custo_dataset = _preparar_dataset_pizza(por_categoria, "custos", total_custos)
        despesa_dataset = _preparar_dataset_pizza(por_categoria, "despesas", total_despesas)

        series_mensais = []
        for mes in range(mes_inicio, mes_fim + 1):
            custos_mes = por_mes[mes]["custos"]
            despesas_mes = por_mes[mes]["despesas"]
            total_mes = custos_mes + despesas_mes
            receita_mes = receita_por_mes.get(mes, 0.0)
            series_mensais.append({
                "mes": MESES_PT.get(mes, str(mes)),
                "mes_curto": f"{MESES_CURTOS.get(mes, str(mes))}/{str(ano)[2:]}",
                "custos": round(custos_mes, 2),
                "despesas": round(despesas_mes, 2),
                "total": round(total_mes, 2),
                "receita": round(receita_mes, 2)
            })

        centros_lista = []
        for slug, valor in centros_totais.items():
            if valor <= 0:
                continue
            centros_lista.append({
                "slug": slug,
                "centro": CENTRO_LABELS.get(slug, CENTRO_LABELS["outros"]),
                "valor": round(valor, 2),
                "percentual": round(valor / total_gastos * 100, 2) if total_gastos > 0 else 0.0
            })
        centros_lista.sort(key=lambda item: item["valor"], reverse=True)

        natureza_resumo = {}
        for chave in ("fixos", "variaveis"):
            valor = natureza_totais.get(chave, 0.0)
            natureza_resumo[chave] = {
                "valor": round(valor, 2),
                "percentual": round(valor / total_gastos * 100, 2) if total_gastos > 0 else 0.0
            }

        resumo_tipos = {
            "custos": {
                "valor": round(total_custos, 2),
                "percentual": round(total_custos / total_gastos * 100, 2) if total_gastos > 0 else 0.0
            },
            "despesas": {
                "valor": round(total_despesas, 2),
                "percentual": round(total_despesas / total_gastos * 100, 2) if total_gastos > 0 else 0.0
            }
        }

        valor_medio = round(total_gastos / registros_processados, 2) if registros_processados > 0 else 0.0
        insight = _gerar_insight(total_gastos, perc_sobre_receita, top_categorias, centros_lista, natureza_resumo)

        return {
            "ano": ano,
            "mes_inicio": mes_inicio,
            "mes_fim": mes_fim,
            "periodo_label": periodo_label,
            "receita_operacional": round(receita_total, 2),
            "custos_operacionais": round(total_custos, 2),
            "despesas_operacionais": round(total_despesas, 2),
            "total_gastos": round(total_gastos, 2),
            "perc_sobre_receita": round(perc_sobre_receita, 2),
            "margem_percentual": round(margem_percentual, 2),
            "resumo_tipos": resumo_tipos,
            "natureza_resumo": natureza_resumo,
            "top_categorias": top_categorias,
            "categoria_breakdown": categoria_breakdown,
            "custos_pizza": list(custo_dataset),
            "despesas_pizza": list(despesa_dataset),
            "series_mensais": series_mensais,
            "por_centro_custo": centros_lista,
            "insight": insight,
            "qtd_registros": registros_processados,
            "valor_medio": valor_medio,
            "valor_min_aplicado": valor_min_f,
            "valor_max_aplicado": valor_max_f
        }

    except Exception as exc:  # pragma: no cover - fallback de segurança
        logger.error(f"Erro ao calcular Despesas & Custos: {exc}", exc_info=True)
        return {
            "ano": ano,
            "mes_inicio": mes_inicio,
            "mes_fim": mes_fim,
            "periodo_label": _formatar_periodo(ano, mes_inicio, mes_fim),
            "receita_operacional": 0.0,
            "custos_operacionais": 0.0,
            "despesas_operacionais": 0.0,
            "total_gastos": 0.0,
            "perc_sobre_receita": 0.0,
            "margem_percentual": 0.0,
            "resumo_tipos": {
                "custos": {"valor": 0.0, "percentual": 0.0},
                "despesas": {"valor": 0.0, "percentual": 0.0}
            },
            "natureza_resumo": {
                "fixos": {"valor": 0.0, "percentual": 0.0},
                "variaveis": {"valor": 0.0, "percentual": 0.0}
            },
            "top_categorias": [],
            "categoria_breakdown": [],
            "custos_pizza": [],
            "despesas_pizza": [],
            "series_mensais": [],
            "por_centro_custo": [],
            "insight": "Sem dados disponíveis para o período selecionado.",
            "qtd_registros": 0,
            "valor_medio": 0.0,
            "valor_min_aplicado": valor_min_f,
            "valor_max_aplicado": valor_max_f
        }
