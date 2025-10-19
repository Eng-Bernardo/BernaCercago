"""
WSGI entry point for Gunicorn
"""

import os
from app import create_app
from config import config

# Determina o ambiente (development, production, etc.)
env = os.environ.get('FLASK_ENV', 'production')

# Cria a aplicação com a configuração apropriada
application = create_app(config.get(env, config['default']))

if __name__ == "__main__":
    application.run()