import sys
sys.path.insert(0, 'flask_app')
from flask_app.utils.supabase_client import SupabaseClient
from collections import Counter

supabase = SupabaseClient(schema="cercargo")
dre_data = supabase.query(table="dre", select="classe,grupocodccdesc", filters={})

# Contar classes únicas
classes = Counter([r.get('classe', 'NULL') for r in dre_data])
categorias = Counter([r.get('grupocodccdesc', 'NULL') for r in dre_data])

print("=" * 80)
print("CLASSES DISPONÍVEIS NA TABELA DRE:")
print("=" * 80)
for classe, count in classes.most_common(20):
    print(f"  {classe}: {count} registros")

print("\n" + "=" * 80)
print("CATEGORIAS (grupocodccdesc) DISPONÍVEIS:")
print("=" * 80)
for cat, count in categorias.most_common(30):
    print(f"  {cat}: {count} registros")
