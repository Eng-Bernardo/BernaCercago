"""Blueprint do módulo Cadastros."""

from flask import Blueprint

cadastros_bp = Blueprint(
    "cadastros",
    __name__,
    template_folder="templates",
    static_folder="static"
)

from . import routes  # noqa: E402,F401
