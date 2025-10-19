#!/bin/bash

# Script de setup inicial do deploy automatizado
# Execute uma única vez no servidor

echo "🚀 Configurando Deploy Automático com GitHub Actions + Watchtower"
echo ""

# 1. Verificar Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker não encontrado. Instale via: apt install docker.io"
    exit 1
fi

echo "✅ Docker instalado: $(docker --version)"

# 2. Fazer login no GHCR
echo ""
echo "📝 Agora você vai fazer login no GitHub Container Registry"
echo "⚠️  Use seu username do GitHub e um Personal Access Token"
echo ""
read -p "Digite seu username do GitHub: " GITHUB_USER
read -s -p "Digite seu Personal Access Token (será oculto): " GITHUB_TOKEN
echo ""

# 3. Login no GHCR
echo "🔐 Fazendo login no GHCR..."
echo $GITHUB_TOKEN | docker login ghcr.io -u $GITHUB_USER --password-stdin

if [ $? -eq 0 ]; then
    echo "✅ Login no GHCR realizado com sucesso!"
else
    echo "❌ Falha ao fazer login no GHCR"
    exit 1
fi

# 4. Voltar para o diretório do projeto
cd /opt/cercargoportal || exit 1

# 5. Parar containers antigos
echo ""
echo "🛑 Parando containers antigos..."
docker compose down

# 6. Fazer pull da imagem
echo ""
echo "📥 Fazendo pull da imagem do GHCR..."
docker compose pull

# 7. Iniciar tudo
echo ""
echo "🚀 Iniciando stack com imagem do GHCR..."
docker compose up -d

# 8. Aguardar n8n
echo ""
echo "⏳ Aguardando criação de n8n_data..."
while [ ! -d "./n8n_data" ]; do
  sleep 1
done

echo "🔧 Corrigindo permissões..."
chown -R 1000:1000 ./n8n_data

# 9. Resumo final
echo ""
echo "✅ Setup completo!"
echo ""
echo "📊 Status dos containers:"
docker compose ps
echo ""
echo "🌐 Acesse:"
echo "  Portal Flask: https://portalcercargo.com.br"
echo "  N8N: https://n8n.portalcercargo.com.br"
echo "  Evolution: https://evo.portalcercargo.com.br"
echo ""
echo "🔄 Watchtower está ativo e vai atualizar automaticamente!"
echo "   Verifique os logs: docker logs -f watchtower"
echo ""
