"""Blueprint do módulo Financeiro."""

from flask import Blueprint

financeiro_bp = Blueprint(
    "financeiro",
    __name__,
    template_folder="templates",
    static_folder="static"
)

# Importa rotas para registrar os endpoints no blueprint
from . import routes  # noqa: E402,F401
