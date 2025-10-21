"""Rotas do módulo Financeiro."""

from flask import render_template

from flask_app.utils.data_loader import load_json_data

from . import financeiro_bp


@financeiro_bp.route("/dre")
def dre():
    dados = load_json_data("financeiro", "dre.json")
    return render_template(
        "financeiro/dre.html",
        dados=dados,
        module="financeiro",
        active_page="dre"
    )


@financeiro_bp.route("/fluxo-caixa")
def fluxo_caixa():
    dados = load_json_data("financeiro", "fluxo_caixa.json")
    return render_template(
        "financeiro/fluxo_caixa.html",
        dados=dados,
        module="financeiro",
        active_page="fluxo_caixa"
    )


@financeiro_bp.route("/contas-receber")
def contas_receber():
    dados = load_json_data("financeiro", "contas_receber.json")
    return render_template(
        "financeiro/contas_receber.html",
        dados=dados,
        module="financeiro",
        active_page="contas_receber"
    )


@financeiro_bp.route("/contas-pagar")
def contas_pagar():
    dados = load_json_data("financeiro", "contas_pagar.json")
    return render_template(
        "financeiro/contas_pagar.html",
        dados=dados,
        module="financeiro",
        active_page="contas_pagar"
    )


@financeiro_bp.route("/receitas-metas")
def receitas_metas():
    dados = load_json_data("financeiro", "metas.json")
    return render_template(
        "financeiro/receitas_metas.html",
        dados=dados,
        module="financeiro",
        active_page="receitas_metas"
    )


@financeiro_bp.route("/despesas-custos")
def despesas_custos():
    dados = load_json_data("financeiro", "despesas.json")
    return render_template(
        "financeiro/despesas_custos.html",
        dados=dados,
        module="financeiro",
        active_page="despesas_custos"
    )
