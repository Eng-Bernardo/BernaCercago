"""Cálculos e datasets para a tela de Análise de Motoristas."""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, Iterable, List, Optional, Tuple

from flask_app.utils.supabase_client import SupabaseClient

logger = logging.getLogger(__name__)

MESES_CURTOS = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr",
    5: "Mai", 6: "Jun", 7: "Jul", 8: "Ago",
    9: "Set", 10: "Out", 11: "Nov", 12: "Dez"
}

MESES_LONGOS = {
    1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
    5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
    9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
}


def _obter_anos_disponiveis() -> List[int]:
    """Busca os anos disponíveis na tabela posicao_container_bi."""
    try:
        supabase = SupabaseClient(schema="cercargo")
        
        # Buscar apenas o campo de data para extrair anos
        # Usar limit maior para garantir que pegamos diversos anos
        dados = supabase.query(
            table="posicao_container_bi",
            select="emissao",
            filters={},
            order="emissao.desc",
            limit=100
        )
        
        anos = set()
        for registro in dados:
            emissao = registro.get("emissao")
            if emissao:
                try:
                    ano = int(emissao[:4])
                    anos.add(ano)
                except (ValueError, TypeError):
                    continue
        
        return sorted(anos, reverse=True)
    
    except Exception as exc:
        logger.exception("Erro ao obter anos disponíveis: %s", exc)
        # Retornar anos padrão em caso de erro
        ano_atual = datetime.now().year
        return [ano_atual, ano_atual - 1, ano_atual - 2]


def _parse_data(value: Any) -> Optional[date]:
    """Converte valores vindos do Supabase em ``date``."""
    if not value:
        return None

    if isinstance(value, date):
        return value

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, str):
        try:
            return datetime.strptime(value[:10], "%Y-%m-%d").date()
        except ValueError:
            try:
                return datetime.strptime(value.split("T")[0], "%Y-%m-%d").date()
            except ValueError:
                logger.debug("Não foi possível converter data: %%s", value)
                return None

    return None


def _format_periodo(data_inicial: date, data_final: date) -> str:
    if not data_inicial or not data_final:
        return "Período não informado"

    if data_inicial.year == data_final.year:
        if data_inicial.month == data_final.month:
            return f"{MESES_CURTOS.get(data_inicial.month, data_inicial.month)}/{str(data_inicial.year)[2:]}"
        return (
            f"{MESES_CURTOS.get(data_inicial.month, data_inicial.month)}/{str(data_inicial.year)[2:]}"
            f" a {MESES_CURTOS.get(data_final.month, data_final.month)}/{str(data_final.year)[2:]}"
        )

    return (
        f"{MESES_CURTOS.get(data_inicial.month, data_inicial.month)}/{str(data_inicial.year)[2:]}"
        f" a {MESES_CURTOS.get(data_final.month, data_final.month)}/{str(data_final.year)[2:]}"
    )


def _empty_response(ano: Optional[int] = None, anos: Optional[Iterable[int]] = None) -> Dict[str, Any]:
    anos_disponiveis = sorted(set(anos or []), reverse=True)
    ano_base = ano or (anos_disponiveis[0] if anos_disponiveis else datetime.now().year)

    return {
        "periodo": "Sem dados disponíveis",
        "total_viagens": 0,
        "total_faturado": 0.0,
        "total_custo_agregados": 0.0,
        "margem_total": 0.0,
        "margem_percentual": 0.0,
        "margem_media_percentual": 0.0,
        "ticket_medio_global": 0.0,
        "custo_medio_viagem": None,
        "motoristas": [],
        "viagens_detalhadas": {},
        "performance_mensal": [],
        "top_rotas": [],
        "comentarios": "Não foi possível carregar os dados de motoristas.",
        "ano_base": ano_base,
        "anos_disponiveis": anos_disponiveis,
        "mes_inicio": 1,
        "mes_fim": 12
    }


def _carregar_custos_por_contrato(
    supabase: SupabaseClient,
    contratos: Iterable[Any]
) -> Dict[Any, Decimal]:
    contratos_set = {contrato for contrato in contratos if contrato is not None}
    if not contratos_set:
        return {}

    try:
        pagar_data = supabase.query(
            table="pagar_bi",
            select="nrocontrato,valorpago,valor,resumoplanocontas,pago",
            filters={},
            limit=4000
        )
    except Exception as exc:  # pragma: no cover - integração externa
        logger.exception("Falha ao consultar pagar_bi: %%s", exc)
        return {}

    custos: Dict[Any, Decimal] = defaultdict(Decimal)

    for registro in pagar_data:
        contrato = registro.get("nrocontrato")
        if contrato not in contratos_set:
            continue

        resumo = (registro.get("resumoplanocontas") or "").upper()
        if resumo and "AGREG" not in resumo:
            continue

        pago = registro.get("pago")
        if pago and str(pago).upper() == "N":
            continue

        valor_ref = registro.get("valorpago")
        if valor_ref in (None, ""):
            valor_ref = registro.get("valor")

        try:
            valor = Decimal(str(valor_ref or 0))
        except (ArithmeticError, ValueError, TypeError):
            continue

        if valor == 0:
            continue

        custos[contrato] += abs(valor)

    return custos


def calcular_analise_motoristas(
    ano: Optional[int] = None,
    mes_inicial: Optional[int] = None,
    mes_final: Optional[int] = None,
    motoristas_filtro: Optional[List[str]] = None
) -> Dict[str, Any]:
    """Gera os indicadores da tela de motoristas."""
    try:
        supabase = SupabaseClient(schema="cercargo")
    except Exception as exc:  # pragma: no cover - integração externa
        logger.exception("Não foi possível inicializar o Supabase: %s", exc)
        return _empty_response(ano=ano)

    # Primeiro, buscar apenas anos disponíveis se não foi especificado
    if ano is None:
        ano = datetime.now().year
    
    # Buscar dados do ano específico para performance
    data_inicio = f"{ano}-01-01"
    data_fim = f"{ano}-12-31"

    try:
        posicao_data = supabase.query(
            table="posicao_container_bi",
            select="proprietario,nrocontrato,nroprocesso,vlrtotal,pagador,emissao,origem,destino",
            filters={
                'emissao': f'gte.{data_inicio}',
                'emissao': f'lte.{data_fim}'
            },
            order="emissao.asc"
        )
        logger.info(f"✓ Query Supabase retornou {len(posicao_data)} registros de posicao_container_bi para {ano}")
    except Exception as exc:  # pragma: no cover - integração externa
        logger.exception("Falha ao consultar posicao_container_bi: %s", exc)
        return _empty_response(ano=ano)

    registros_validos: List[Dict[str, Any]] = []

    for registro in posicao_data:
        data_emissao = _parse_data(registro.get("emissao"))
        if not data_emissao:
            continue

        valor_bruto = registro.get("vlrtotal")
        try:
            valor = Decimal(str(valor_bruto or 0))
        except (ArithmeticError, ValueError, TypeError):
            continue

        registros_validos.append(
            {
                "proprietario": (registro.get("proprietario") or "").strip() or "MOTORISTA NÃO IDENTIFICADO",
                "nrocontrato": registro.get("nrocontrato"),
                "nroprocesso": registro.get("nroprocesso"),
                "pagador": registro.get("pagador"),
                "origem": registro.get("origem"),
                "destino": registro.get("destino"),
                "valor": valor,
                "data_emissao": data_emissao
            }
        )

    if not registros_validos:
        logger.warning("Nenhum registro válido encontrado após parse dos dados")
        anos_disponiveis = _obter_anos_disponiveis()
        return _empty_response(ano=ano, anos=anos_disponiveis)

    logger.info(f"✓ {len(registros_validos)} registros válidos após parse")

    # Buscar anos disponíveis separadamente
    anos_disponiveis = _obter_anos_disponiveis()
    ano_base = ano

    logger.info(f"✓ Anos disponíveis: {anos_disponiveis}, Ano base selecionado: {ano_base}")

    mes_inicio = mes_inicial or 1
    mes_fim = mes_final or 12
    if mes_inicio > mes_fim:
        mes_inicio, mes_fim = mes_fim, mes_inicio

    # Filtrar apenas por mês, ano já foi filtrado na query
    registros_filtrados = [
        registro for registro in registros_validos
        if mes_inicio <= registro["data_emissao"].month <= mes_fim
    ]
    
    logger.info(f"✓ {len(registros_filtrados)} registros após filtro de meses {mes_inicio}-{mes_fim}")

    # Aplicar filtro de motoristas se especificado
    if motoristas_filtro:
        registros_filtrados = [
            registro for registro in registros_filtrados
            if registro["proprietario"] in motoristas_filtro
        ]
        logger.info(f"✓ {len(registros_filtrados)} registros após filtro de motoristas: {motoristas_filtro}")

    if not registros_filtrados:
        # fallback para o ano completo
        logger.warning(f"Nenhum registro no período {mes_inicio}-{mes_fim}, usando ano completo")
        registros_filtrados = registros_validos
        mes_inicio = 1
        mes_fim = 12
        logger.info(f"✓ Fallback: {len(registros_filtrados)} registros para ano {ano_base} completo")

    if not registros_filtrados:
        logger.error(f"Nenhum registro encontrado para ano {ano_base}")
        return _empty_response(ano=ano_base, anos=anos_disponiveis)

    contratos_alvo = {
        registro["nrocontrato"]
        for registro in registros_filtrados
        if registro["nrocontrato"] is not None
    }

    custos_por_contrato = _carregar_custos_por_contrato(supabase, contratos_alvo)

    registros_por_contrato: Dict[Any, List[Dict[str, Any]]] = defaultdict(list)
    for registro in registros_filtrados:
        contrato = registro["nrocontrato"]
        if contrato is not None:
            registros_por_contrato[contrato].append(registro)

    receita_por_contrato: Dict[Any, Decimal] = {
        contrato: sum(item["valor"] for item in itens)
        for contrato, itens in registros_por_contrato.items()
    }

    total_viagens = len(registros_filtrados)
    total_faturado = sum(registro["valor"] for registro in registros_filtrados)
    total_faturado_agregados = Decimal("0")
    total_custo_agregados = Decimal("0")
    total_viagens_agregados = 0

    performance_mensal_map: Dict[Tuple[int, int], Dict[str, Any]] = defaultdict(lambda: {"viagens": 0, "faturamento": Decimal("0")})
    rotas_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"viagens": 0, "faturamento": Decimal("0")})
    motoristas_map: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
        "viagens": 0,
        "faturado": Decimal("0"),
        "custo": Decimal("0"),
        "faturado_agregado": Decimal("0"),
        "tem_margem": False,
        "detalhes": []
    })

    for registro in registros_filtrados:
        motorista = registro["proprietario"]
        data_emissao = registro["data_emissao"]
        contrato = registro["nrocontrato"]
        valor = registro["valor"]

        custo_valor: Optional[Decimal] = None
        if contrato in custos_por_contrato:
            total_custo_contrato = custos_por_contrato[contrato]
            receita_contrato = receita_por_contrato.get(contrato, Decimal("0"))
            if receita_contrato > 0:
                custo_valor = (valor / receita_contrato) * total_custo_contrato
            else:
                qtd_itens = len(registros_por_contrato.get(contrato, [registro]))
                custo_valor = total_custo_contrato / Decimal(qtd_itens)

        margin_valor: Optional[Decimal] = None
        if custo_valor is not None:
            margin_valor = valor - custo_valor
            total_custo_agregados += custo_valor
            total_faturado_agregados += valor
            total_viagens_agregados += 1

        performance_mensal_map[(data_emissao.year, data_emissao.month)]["viagens"] += 1
        performance_mensal_map[(data_emissao.year, data_emissao.month)]["faturamento"] += valor

        rota_label = f"{registro.get('origem') or 'N/I'} → {registro.get('destino') or 'N/I'}"
        rotas_map[rota_label]["viagens"] += 1
        rotas_map[rota_label]["faturamento"] += valor

        motorista_info = motoristas_map[motorista]
        motorista_info["viagens"] += 1
        motorista_info["faturado"] += valor
        if custo_valor is not None:
            motorista_info["custo"] += custo_valor
            motorista_info["faturado_agregado"] += valor
            motorista_info["tem_margem"] = True

        motorista_info["detalhes"].append(
            {
                "processo": registro.get("nroprocesso") or "N/I",
                "data": data_emissao.strftime("%d/%m/%Y"),
                "data_sort": data_emissao,
                "cliente": registro.get("pagador") or "N/I",
                "origem": registro.get("origem") or "N/I",
                "destino": registro.get("destino") or "N/I",
                "valor": valor,
                "custo": custo_valor,
                "margem": margin_valor
            }
        )

    margem_total = total_faturado_agregados - total_custo_agregados
    margem_percentual = float(margem_total / total_faturado_agregados * 100) if total_faturado_agregados > 0 else 0.0

    motoristas_lista: List[Dict[str, Any]] = []
    margem_media_acum = Decimal("0")
    qtd_motoristas_com_margem = 0

    for nome, info in motoristas_map.items():
        viagens = info["viagens"]
        faturado = info["faturado"]
        ticket_medio = faturado / viagens if viagens else Decimal("0")

        custo_total: Optional[Decimal] = None
        margem_bruta: Optional[Decimal] = None
        margem_percentual_motorista: Optional[float] = None
        custo_medio: Optional[Decimal] = None

        if info["tem_margem"]:
            custo_total = info["custo"]
            margem_bruta = info["faturado"] - custo_total
            margem_percentual_motorista = float(margem_bruta / faturado * 100) if faturado > 0 else 0.0
            custo_medio = custo_total / viagens if viagens else Decimal("0")
            margem_media_acum += Decimal(str(margem_percentual_motorista))
            qtd_motoristas_com_margem += 1

        motoristas_lista.append(
            {
                "nome": nome,
                "tipo": "Agregado" if info["tem_margem"] else "Frota Própria",
                "qtd_viagens": viagens,
                "total_faturado": float(faturado),
                "custo_total": float(custo_total) if custo_total is not None else None,
                "margem_bruta": float(margem_bruta) if margem_bruta is not None else None,
                "margem_percentual": margem_percentual_motorista,
                "ticket_medio": float(ticket_medio),
                "custo_medio": float(custo_medio) if custo_medio is not None else None,
                "tem_margem": info["tem_margem"]
            }
        )

    motoristas_lista.sort(
        key=lambda item: (
            item["margem_bruta"] is not None,
            item["margem_bruta"] if item["margem_bruta"] is not None else float("-inf")
        ),
        reverse=True
    )

    viagens_detalhadas: Dict[str, List[Dict[str, Any]]] = {}
    for idx, motorista in enumerate(motoristas_lista, start=1):
        motorista["id"] = idx
        detalhes = motoristas_map[motorista["nome"]]["detalhes"]
        detalhes_ordenados = sorted(detalhes, key=lambda item: item["data_sort"], reverse=True)

        viagens_detalhadas[str(idx)] = [
            {
                "processo": det["processo"],
                "data": det["data"],
                "cliente": det["cliente"],
                "origem": det["origem"],
                "destino": det["destino"],
                "valor": float(det["valor"]),
                "custo": float(det["custo"]) if det["custo"] is not None else None,
                "margem": float(det["margem"]) if det["margem"] is not None else None
            }
            for det in detalhes_ordenados
        ]

    performance_mensal = [
        {
            "mes": f"{MESES_CURTOS.get(mes, mes)}/{str(ano)[2:]}",
            "viagens": dados["viagens"],
            "faturamento": float(dados["faturamento"])
        }
        for (ano, mes), dados in sorted(performance_mensal_map.items())
    ]

    top_rotas = [
        {
            "rota": rota,
            "viagens": info["viagens"],
            "faturamento": float(info["faturamento"]) 
        }
        for rota, info in sorted(rotas_map.items(), key=lambda item: item[1]["faturamento"], reverse=True)[:5]
    ]

    # Formatar período baseado nos filtros aplicados, não nos dados reais
    # Isso garante que "Jan/25 a Dez/25" apareça mesmo se só houver dados em maio
    from datetime import date as Date
    data_inicial_filtro = Date(ano_base, mes_inicio, 1)
    # Último dia do mês final
    if mes_fim == 12:
        data_final_filtro = Date(ano_base, 12, 31)
    else:
        from calendar import monthrange
        ultimo_dia = monthrange(ano_base, mes_fim)[1]
        data_final_filtro = Date(ano_base, mes_fim, ultimo_dia)
    
    periodo = _format_periodo(data_inicial_filtro, data_final_filtro)

    margem_media_percentual = (
        float(margem_media_acum / qtd_motoristas_com_margem)
        if qtd_motoristas_com_margem > 0 else 0.0
    )

    ticket_medio_global = float(total_faturado / total_viagens) if total_viagens else 0.0
    custo_medio_viagem = (
        float(total_custo_agregados / total_viagens_agregados)
        if total_viagens_agregados > 0 else None
    )

    perc_faturamento_agregados = (
        float(total_faturado_agregados / total_faturado * 100)
        if total_faturado > 0 else 0.0
    )

    melhores = [m for m in motoristas_lista if m["tem_margem"]]
    comentario_motorista = ""
    if melhores:
        top_motorista = melhores[0]
        comentario_motorista = (
            f"{top_motorista['nome']} lidera a margem com {top_motorista['margem_percentual']:.1f}% "
            f"e ticket médio de R$ {top_motorista['ticket_medio']:,.2f}."
        )

    comentarios = (
        f"Analisamos {total_viagens} viagens no período. "
        f"Os agregados responderam por {perc_faturamento_agregados:.1f}% do faturamento "
        f"com margem média de {margem_media_percentual:.1f}%. {comentario_motorista}"
    ).strip()

    return {
        "periodo": periodo,
        "total_viagens": total_viagens,
        "total_faturado": float(total_faturado),
        "total_custo_agregados": float(total_custo_agregados),
        "margem_total": float(margem_total),
        "margem_percentual": round(margem_percentual, 2),
        "margem_media_percentual": round(margem_media_percentual, 2),
        "ticket_medio_global": round(ticket_medio_global, 2),
        "custo_medio_viagem": round(custo_medio_viagem, 2) if custo_medio_viagem is not None else None,
        "motoristas": motoristas_lista,
        "viagens_detalhadas": viagens_detalhadas,
        "performance_mensal": performance_mensal,
        "top_rotas": top_rotas,
        "comentarios": comentarios,
        "ano_base": ano_base,
        "anos_disponiveis": sorted(anos_disponiveis, reverse=True),
        "mes_inicio": mes_inicio,
        "mes_fim": mes_fim
    }
