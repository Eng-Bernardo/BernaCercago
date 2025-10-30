"""
Script de Padronização Automática dos Templates Financeiros
Aplica o design system minimalista em todos os templates
"""

import os
import re

# Diretório dos templates
TEMPLATES_DIR = r"V:\02. Desenvolvimento\Projetos - Dev\cercargoportal\flask_app\modules\financeiro\templates\financeiro"

def remove_inline_styles(content):
    """Remove tags <style> inline dos templates"""
    # Remove tudo entre <style> e </style>
    content = re.sub(r'<style>.*?</style>', '', content, flags=re.DOTALL)
    return content

def replace_border_radius(content):
    """Substitui border-radius fixos por variáveis CSS"""
    content = content.replace('border-radius: 8px', 'border-radius: var(--border-radius)')
    content = content.replace('border-radius: 4px', 'border-radius: var(--border-radius-sm)')
    content = content.replace('border-radius: 12px', 'border-radius: var(--border-radius)')
    return content

def replace_colors(content):
    """Substitui cores fixas por variáveis CSS"""
    color_map = {
        '#28a745': 'var(--success-color)',
        '#dc3545': 'var(--danger-color)',
        '#ffc107': 'var(--warning-color)',
        '#17a2b8': 'var(--info-color)',
        '#007bff': 'var(--primary-color)',
        '#667eea': 'var(--primary-color)',
        '#f8f9fa': 'var(--gray-50)',
        '#333': 'var(--text-primary)',
        '#666': 'var(--text-secondary)',
        '#888': 'var(--text-muted)',
    }
    
    for old_color, new_color in color_map.items():
        content = content.replace(f'color: {old_color}', f'color: {new_color}')
        content = content.replace(f'background: {old_color}', f'background: {new_color}')
        content = content.replace(f'background-color: {old_color}', f'background-color: {new_color}')
    
    return content

def add_loader_script(content):
    """Adiciona o script de loading se não existir"""
    loader_script = '''<script src="{{ url_for('financeiro.static', filename='js/financeiro-loader.js') }}"></script>'''
    
    # Verifica se já tem o script
    if 'financeiro-loader.js' not in content:
        # Adiciona antes do Chart.js
        content = content.replace(
            '<script src="https://cdn.jsdelivr.net/npm/chart.js',
            f'{loader_script}\n<script src="https://cdn.jsdelivr.net/npm/chart.js'
        )
    
    return content

def process_template(filepath):
    """Processa um template aplicando todas as padronizações"""
    print(f"Processando: {os.path.basename(filepath)}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original_content = content
    
    # Aplicar transformações
    content = remove_inline_styles(content)
    content = replace_border_radius(content)
    content = replace_colors(content)
    content = add_loader_script(content)
    
    # Salvar apenas se houver mudanças
    if content != original_content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✓ Atualizado com sucesso!")
        return True
    else:
        print(f"  - Nenhuma mudança necessária")
        return False

def main():
    """Processa todos os templates do diretório"""
    print("=" * 60)
    print("PADRONIZAÇÃO AUTOMÁTICA DOS TEMPLATES FINANCEIROS")
    print("=" * 60)
    print()
    
    templates = [
        'dashboard.html',
        'faturamento.html',
        'fluxo_caixa.html',
        'posicao_financeira.html',
        'dre.html',
        'receitas_metas.html',
        'despesas_custos.html',
        'motoristas.html'
    ]
    
    updated_count = 0
    
    for template in templates:
        filepath = os.path.join(TEMPLATES_DIR, template)
        if os.path.exists(filepath):
            if process_template(filepath):
                updated_count += 1
        else:
            print(f"AVISO: {template} não encontrado!")
    
    print()
    print("=" * 60)
    print(f"Concluído! {updated_count}/{len(templates)} arquivos atualizados")
    print("=" * 60)

if __name__ == '__main__':
    main()
