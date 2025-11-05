"""
Script para corrigir imports de flask_app. para imports relativos
"""
import os
import re
from pathlib import Path

# Diretório raiz do projeto
flask_app_dir = Path(__file__).parent / "flask_app"

# Padrões de substituição
patterns = [
    (r'from flask_app\.utils\.', 'from utils.'),
    (r'from flask_app\.modules\.financeiro\.', 'from modules.financeiro.'),
    (r'from flask_app\.modules\.processos\.', 'from modules.processos.'),
    (r'from flask_app\.modules\.cadastros\.', 'from modules.cadastros.'),
]

def fix_file(filepath):
    """Corrige os imports em um arquivo"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    
    # Aplica todas as substituições
    for pattern, replacement in patterns:
        content = re.sub(pattern, replacement, content)
    
    # Se houve mudanças, salva o arquivo
    if content != original_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Corrigido: {filepath}")
        return True
    return False

def main():
    """Processa todos os arquivos Python no projeto"""
    fixed_count = 0
    
    # Processa todos os arquivos .py dentro de flask_app
    for py_file in flask_app_dir.rglob("*.py"):
        if fix_file(py_file):
            fixed_count += 1
    
    print(f"\n🎉 Total de arquivos corrigidos: {fixed_count}")

if __name__ == "__main__":
    main()
