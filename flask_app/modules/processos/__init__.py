"""Blueprint do módulo Processos."""

from flask import Blueprint

processos_bp = Blueprint(
    "processos",
    __name__,
    template_folder="templates",
    static_folder="static"
)

from . import routes  # noqa: E402,F401
