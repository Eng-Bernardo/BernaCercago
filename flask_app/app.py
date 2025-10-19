from flask import Flask, render_template, jsonify, request
import os

# Inicializar Flask app com caminhos corretos para static e templates
app = Flask(__name__, 
    static_folder=os.path.join(os.path.dirname(__file__), 'static'),
    template_folder=os.path.join(os.path.dirname(__file__), 'templates')
)

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-key-change-in-production')


@app.route("/")
def index():
    """Tela de login principal"""
    return render_template("index.html")


@app.route("/api/login", methods=["POST"])
def api_login():
    """API para autenticação de usuário"""
    try:
        data = request.get_json()
        email = data.get('email', '').strip()
        password = data.get('password', '')

        # Validar campos obrigatórios
        if not email or not password:
            return jsonify({
                'success': False,
                'message': 'Email e senha são obrigatórios'
            }), 400

        # TODO: Implementar autenticação real com banco de dados
        # Por enquanto, aceitar qualquer email/senha para testes
        if email and len(password) >= 6:
            return jsonify({
                'success': True,
                'message': 'Login realizado com sucesso',
                'redirect': '/dashboard'
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': 'Email ou senha incorretos'
            }), 401

    except Exception as e:
        print(f"Erro no login: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'Erro ao processar login'
        }), 500


@app.route("/dashboard")
def dashboard():
    """Dashboard principal (protegido)"""
    # TODO: Adicionar verificação de autenticação
    return "Dashboard - Em desenvolvimento"


@app.route("/forgot-password")
def forgot_password():
    """Página de recuperação de senha"""
    return render_template("forgot_password.html")


@app.route("/register")
def register():
    """Página de registro"""
    return render_template("register.html")


@app.errorhandler(404)
def page_not_found(error):
    """Página 404"""
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_error(error):
    """Página 500"""
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8000, debug=True)
