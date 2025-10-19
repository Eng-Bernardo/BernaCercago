import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

class Config:
    """Configuração base da aplicação"""
    
    # Flask Config
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')
    DEBUG = FLASK_ENV == 'development'
    
    # Supabase Config
    SUPABASE_URL = os.environ.get('SUPABASE_URL')
    SUPABASE_PUBLISHABLE_KEY = os.environ.get('SUPABASE_PUBLISHABLE_KEY')
    SUPABASE_SECRET_KEY = os.environ.get('SUPABASE_SECRET_KEY')
    
    # API Config
    API_VERSION = 'v1'
    API_PREFIX = f'/api/{API_VERSION}'
    
    # Pagination Config
    DEFAULT_PAGE_SIZE = 25
    MAX_PAGE_SIZE = 100
    
    # Currency Config
    DEFAULT_CURRENCY = 'BRL'
    SUPPORTED_CURRENCIES = ['BRL', 'USD', 'EUR']
    
    @staticmethod
    def validate_config():
        """Valida se todas as configurações obrigatórias estão presentes"""
        required_vars = [
            'SUPABASE_URL',
            'SUPABASE_PUBLISHABLE_KEY',
            'SUPABASE_SECRET_KEY'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")

class DevelopmentConfig(Config):
    """Configuração para desenvolvimento"""
    DEBUG = True
    FLASK_ENV = 'development'

class ProductionConfig(Config):
    """Configuração para produção"""
    DEBUG = False
    FLASK_ENV = 'production'

# Dicionário de configurações
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
