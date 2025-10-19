# ⚡ Guia Rápido - Deploy em Novo Servidor
## Replicação Rápida do Portal OnSet

Este é um guia **resumido** para replicar o ambiente em um novo servidor. Para detalhes completos, veja `DEPLOY_PRODUCTION.md`.

---

## 📝 Informações que Você Vai Precisar

Antes de começar, tenha em mãos:

- ✅ **IP do novo servidor**
- ✅ **Domínio/subdomínios** que vai usar
- ✅ **Token GitHub** (ghp_xxxx)
- ✅ **Usuário GitHub**
- ✅ **Acesso SSH root** ao servidor

---

## 🚀 Passo a Passo (30 minutos)

### 1️⃣ Preparar Servidor (5 min)

```bash
# SSH no servidor
ssh root@SEU_IP

# Atualizar e instalar Docker
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin git

# Verificar
docker --version
docker compose version
```

### 2️⃣ Configurar DNS (5-15 min)

No seu provedor de DNS, adicione:

```
Tipo A:  seu-dominio.com.br         → IP_DO_SERVIDOR
Tipo A:  n8n.seu-dominio.com.br     → IP_DO_SERVIDOR
Tipo A:  evo.seu-dominio.com.br     → IP_DO_SERVIDOR
```

Aguarde propagação e teste:
```bash
nslookup seu-dominio.com.br
```

### 3️⃣ Clonar e Configurar Projeto (5 min)

```bash
# Clonar
cd /opt
git clone https://github.com/systemunique/cercargoportal.git
cd cercargoportal

# Editar .env (ajustar domínios e senhas)
nano .env

# Editar Caddyfile (ajustar domínios)
nano Caddyfile
```

**Principais ajustes no `.env`:**
```bash
SERVER_URL=https://evo.SEU-DOMINIO.com.br
N8N_HOST=n8n.SEU-DOMINIO.com.br
CHATWOOT_URL=https://chat.SEU-DOMINIO.com.br
AUTHENTICATION_API_KEY=GERAR_NOVA_CHAVE_ALEATORIA
SECRET_KEY_BASE=GERAR_NOVA_CHAVE_ALEATORIA
```

Gerar chaves:
```bash
openssl rand -hex 32  # Para AUTHENTICATION_API_KEY
openssl rand -hex 64  # Para SECRET_KEY_BASE
```

**Principais ajustes no `Caddyfile`:**
```
seu-dominio.com.br {
    reverse_proxy cercargoportal:8000
}

n8n.seu-dominio.com.br {
    reverse_proxy n8n:5678
}

evo.seu-dominio.com.br {
    reverse_proxy evolution_api:8080
}
```

### 4️⃣ Configurar CI/CD (5 min)

```bash
# 1. Login no GHCR
docker login ghcr.io -u SEU_USUARIO_GITHUB -p SEU_TOKEN_GITHUB

# 2. Criar credenciais para Watchtower
mkdir -p /root/.docker

# 3. Gerar base64 (ANTES: no seu PC local)
# PowerShell: [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("usuario:token"))
# Linux: echo -n "usuario:token" | base64

# 4. Criar config.json
cat > /root/.docker/config.json << 'EOF'
{
  "auths": {
    "ghcr.io": {
      "auth": "COLE_SEU_BASE64_AQUI"
    }
  }
}
EOF

chmod 600 /root/.docker/config.json

# 5. Editar docker-compose.yaml (seção watchtower)
nano docker-compose.yaml

# Ajustar estas linhas:
#   environment:
#     - REPO_USER=SEU_USUARIO_GITHUB
#     - REPO_PASS=SEU_TOKEN_GITHUB
```

### 5️⃣ Subir Stack (2 min)

```bash
docker compose up -d

# Acompanhar logs
docker compose logs -f

# Ou logs individuais
docker logs -f caddy        # SSL
docker logs -f cercargoportal  # Flask
docker logs -f watchtower   # Auto-update
```

### 6️⃣ Aguardar SSL (2-5 min)

```bash
# Ver certificados sendo gerados
docker logs -f caddy

# Você verá mensagens como:
# [INFO] Certificate obtained successfully
```

### 7️⃣ Testar Tudo (2 min)

Abra no navegador:

✅ https://seu-dominio.com.br → Portal Flask  
✅ https://n8n.seu-dominio.com.br → N8N  
✅ https://evo.seu-dominio.com.br → Evolution API  

Todos devem carregar com **HTTPS (cadeado verde)**!

---

## 🔄 Testar Auto-Deploy

```bash
# No seu PC local
cd seu_projeto
echo "# Test" >> README.md
git add .
git commit -m "test: ci/cd"
git push

# No servidor, aguarde 3-5 min e veja:
docker logs -f watchtower

# Deve aparecer:
# "Updating container /cercargoportal"
# "Session done Updated=1"
```

---

## ✅ Checklist Rápido

- [ ] Docker instalado
- [ ] DNS propagado
- [ ] Projeto clonado
- [ ] `.env` e `Caddyfile` ajustados
- [ ] GHCR login feito
- [ ] Watchtower configurado
- [ ] Stack rodando (`docker compose ps`)
- [ ] SSL funcionando (cadeado verde)
- [ ] Auto-deploy testado

---

## 🛠️ Comandos de Emergência

```bash
# Ver status
docker compose ps

# Reiniciar tudo
docker compose down && docker compose up -d

# Ver logs com erro
docker compose logs | grep -i error

# Forçar pull de nova imagem
docker compose pull cercargoportal
docker compose up -d

# Limpar tudo e recomeçar
docker compose down -v
docker system prune -a -f
docker compose up -d
```

---

## 📞 Problemas Comuns

### DNS não propaga
- Aguarde mais tempo (até 30 min)
- Teste com: `nslookup seu-dominio.com.br`

### SSL não gera
- Confirme DNS aponta para IP correto
- Veja logs: `docker logs caddy`
- Porta 80/443 devem estar abertas no firewall

### Watchtower não atualiza
- Verifique credenciais: `cat /root/.docker/config.json`
- Veja logs: `docker logs watchtower`
- Teste manual: `docker compose pull && docker compose up -d`

### GitHub Actions não roda
- Workflow deve estar em `.github/workflows/build.yml` (raiz do repo)
- Verifique: https://github.com/seu-usuario/cercargoportal/actions

---

## 🎯 Próximos 2 Deploys

Para os próximos 2 servidores:

1. **Mude apenas:**
   - IP do servidor
   - Domínios (`.env` e `Caddyfile`)
   - Chaves aleatórias (`.env`)

2. **Mantenha igual:**
   - docker-compose.yaml
   - Estrutura de pastas
   - Credenciais GitHub (mesmo token)

3. **Reutilize:**
   - Mesmo repositório GitHub
   - Mesma imagem Docker (GHCR)
   - Mesmo workflow CI/CD

---

**Tempo total estimado:** 30-40 minutos por servidor

🚀 **Boa sorte nos deploys!**
