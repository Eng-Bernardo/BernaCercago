"""Rotas do módulo Processos."""

from flask import render_template

from flask_app.utils.data_loader import load_json_data

from . import processos_bp


@processos_bp.route("/dashboard")
def dashboard():
    dados = load_json_data("processos", "dashboard.json")
    return render_template(
        "processos/dashboard.html",
        dados=dados,
        module="processos",
        active_page="dashboard"
    )


@processos_bp.route("/consulta")
def consulta():
    dados = load_json_data("processos", "processos.json")
    return render_template(
        "processos/consulta.html",
        dados=dados,
        module="processos",
        active_page="consulta"
    )
