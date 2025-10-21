"""Rotas do módulo Cadastros."""

from flask import render_template

from flask_app.utils.data_loader import load_json_data

from . import cadastros_bp


@cadastros_bp.route("/de-para")
def depara():
    dados = load_json_data("cadastros", "depara.json")
    return render_template(
        "cadastros/depara.html",
        dados=dados,
        module="cadastros",
        active_page="depara"
    )
