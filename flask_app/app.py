from __future__ import annotations

import os
import sys
from typing import Any

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from flask import Flask, jsonify, render_template, request

try:
    from config import Config
except ImportError:  # pragma: no cover - fallback para execução via pacote
    from flask_app.config import Config


def create_app(config_class: type[Config] | None = None) -> Flask:
    """Cria e configura a aplicação Flask."""

    config_class = config_class or Config

    app = Flask(
        __name__,
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
        template_folder=os.path.join(os.path.dirname(__file__), "templates")
    )
    app.config.from_object(config_class)

    register_blueprints(app)
    register_template_filters(app)
    register_routes(app)
    register_error_handlers(app)

    return app


def register_blueprints(app: Flask) -> None:
    """Registra blueprints dos módulos."""

    try:
        from modules.financeiro import financeiro_bp
        from modules.processos import processos_bp
        from modules.cadastros import cadastros_bp
    except ImportError:  # pragma: no cover - fallback para execução via pacote
        from flask_app.modules.financeiro import financeiro_bp
        from flask_app.modules.processos import processos_bp
        from flask_app.modules.cadastros import cadastros_bp

    app.register_blueprint(financeiro_bp, url_prefix="/financeiro")
    app.register_blueprint(processos_bp, url_prefix="/processos")
    app.register_blueprint(cadastros_bp, url_prefix="/cadastros")


def register_template_filters(app: Flask) -> None:
    """Adiciona filtros personalizados para templates Jinja."""

    def _format_currency(value: Any) -> str:
        try:
            amount = float(value)
        except (TypeError, ValueError):
            amount = 0.0

        sign = "-" if amount < 0 else ""
        formatted = f"{abs(amount):,.2f}".replace(",", "|").replace(".", ",").replace("|", ".")
        return f"{sign}R$ {formatted}"

    def _format_percentual(value: Any, decimals: int = 2) -> str:
        try:
            percent = float(value)
        except (TypeError, ValueError):
            percent = 0.0

        decimals = max(0, int(decimals))
        formatted = f"{percent:.{decimals}f}".replace(".", ",")
        return f"{formatted}%"

    app.add_template_filter(_format_currency, name="currency")
    app.add_template_filter(_format_percentual, name="percentual")


def register_routes(app: Flask) -> None:
    """Registra rotas principais que não pertencem a módulos."""

    @app.route("/")
    def index():
        """Tela de login principal."""
        return render_template("index.html")

    @app.route("/api/login", methods=["POST"])
    def api_login():
        """API para autenticação de usuário."""
        try:
            data = request.get_json() or {}
            email = str(data.get("email", "")).strip()
            password = str(data.get("password", ""))

            # Credenciais de teste hardcoded
            test_email = "cercargo@cercargo.com.br"
            test_password = "Admin@123"

            if not email or not password:
                return jsonify({
                    "success": False,
                    "message": "Email e senha são obrigatórios"
                }), 400

            if email == test_email and password == test_password:
                return jsonify({
                    "success": True,
                    "message": "Login realizado com sucesso",
                    "redirect": "/dashboard"
                }), 200

            return jsonify({
                "success": False,
                "message": "Email ou senha incorretos"
            }), 401

        except Exception as exc:  # pragma: no cover - logado pelo Flask
            app.logger.exception("Erro no login: %s", exc)
            return jsonify({
                "success": False,
                "message": "Erro ao processar login"
            }), 500

    @app.route("/dashboard")
    def dashboard():
        """Dashboard principal (protegido)."""
        return render_template("dashboard.html", module="dashboard", active_page="home")

    @app.route("/forgot-password")
    def forgot_password():
        """Página de recuperação de senha."""
        return render_template("forgot_password.html")

    @app.route("/register")
    def register():
        """Página de registro."""
        return render_template("register.html")


def register_error_handlers(app: Flask) -> None:
    """Registra tratadores de erro customizados."""

    @app.errorhandler(404)
    def page_not_found(error):  # type: ignore[override]
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):  # type: ignore[override]
        return render_template("500.html"), 500


# Instância global para Gunicorn
app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
