#!/bin/bash

echo "🧱 Subindo a stack Docker..."
docker compose up -d

echo "⏳ Aguardando a criação da pasta n8n_data..."
while [ ! -d "./n8n_data" ]; do
  sleep 1
done

echo "🔧 Corrigindo permissões da pasta n8n_data..."
chown -R 1000:1000 ./n8n_data

echo "✅ Stack iniciada com sucesso com permissões corrigidas!"
