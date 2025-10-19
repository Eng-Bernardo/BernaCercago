# 🚀 Deploy Completo - Portal OnSet
## Guia de Implantação do Zero em Novo Servidor

Este documento contém **todos os passos** necessários para replicar o ambiente completo do Portal OnSet em um novo servidor Ubuntu 24 LTS.

---

## 📋 Pré-requisitos

- **Servidor:** Ubuntu 24.04 LTS (Cloud/VPS)
- **Domínio:** Configurado e apontando para o IP do servidor
- **Acesso:** SSH root ou sudo
- **RAM:** Mínimo 4GB (recomendado 8GB)
- **Disco:** Mínimo 20GB

---

## 🔧 PARTE 1: Preparação do Servidor Ubuntu

### 1.1. Atualizar Sistema Operacional

```bash
# SSH no servidor
ssh root@SEU_IP_AQUI

# Atualizar pacotes
apt update && apt upgrade -y

# Instalar dependências básicas
apt install -y curl git wget nano htop net-tools
```

### 1.2. Instalar Docker

```bash
# Remover versões antigas (se existirem)
apt remove -y docker docker-engine docker.io containerd runc

# Instalar Docker
curl -fsSL https://get.docker.com | sh

# Habilitar Docker no boot
systemctl enable docker
systemctl start docker

# Verificar instalação
docker --version
```

### 1.3. Instalar Docker Compose v2

```bash
# Instalar Docker Compose Plugin
apt install -y docker-compose-plugin

# Verificar instalação
docker compose version
```

---

## 🌐 PARTE 2: Configuração de Domínios (DNS)

### 2.1. Configurar Registros DNS

No seu provedor de domínio (Registro.br, Cloudflare, etc), adicione os seguintes registros:

```
Tipo    Nome                    Valor               TTL
A       @                       SEU_IP_AQUI         3600
A       n8n                     SEU_IP_AQUI         3600
A       evo                     SEU_IP_AQUI         3600
A       chat                    SEU_IP_AQUI         3600
```

**Exemplo para `portalcercargo.com.br`:**
- `portalcercargo.com.br` → IP do servidor
- `n8n.portalcercargo.com.br` → IP do servidor
- `evo.portalcercargo.com.br` → IP do servidor
- `chat.portalcercargo.com.br` → IP do servidor (Chatwoot, opcional)

⏰ **Aguarde 5-15 minutos** para propagação DNS.

### 2.2. Verificar Propagação DNS

```bash
# Testar resolução DNS
nslookup portalcercargo.com.br
nslookup n8n.portalcercargo.com.br
nslookup evo.portalcercargo.com.br
```

---

## 📦 PARTE 3: Clonar Repositório e Configurar Projeto

### 3.1. Criar Diretório e Clonar Projeto

```bash
# Criar diretório
cd /opt
git clone https://github.com/systemunique/cercargoportal.git
cd cercargoportal
```

### 3.2. Configurar Arquivo `.env`

```bash
# Criar .env na raiz
nano .env
```

**Cole este conteúdo** (ajuste os valores conforme necessário):

```bash
# === POSTGRESQL ===
POSTGRES_USER=onset
POSTGRES_PASSWORD=onset
POSTGRES_DB=evolution

# === EVOLUTION API (WhatsApp) ===
SERVER_URL=https://evo.portalcercargo.com.br
DATABASE_ENABLED=true
DATABASE_PROVIDER=postgresql
DATABASE_CONNECTION_URI=postgresql://onset:onset@postgres:5432/evolution?schema=public
DATABASE_SAVE_DATA_INSTANCE=true
DATABASE_SAVE_DATA_NEW_MESSAGE=true
DATABASE_SAVE_MESSAGE_UPDATE=true
DATABASE_SAVE_DATA_CONTACTS=true
DATABASE_SAVE_DATA_CHATS=true

REDIS_ENABLED=true
REDIS_URI=redis://redis:6379
REDIS_PREFIX_KEY=evolution

AUTHENTICATION_API_KEY=SUA_CHAVE_ALEATORIA_AQUI_123456
AUTHENTICATION_EXPOSE_IN_FETCH_INSTANCES=true

# === N8N (Automação) ===
N8N_HOST=n8n.portalcercargo.com.br
N8N_PROTOCOL=https
N8N_PORT=5678
WEBHOOK_URL=https://n8n.portalcercargo.com.br

# === CHATWOOT (Suporte - Opcional) ===
CHATWOOT_URL=https://chat.portalcercargo.com.br
POSTGRES_PASSWORD_CHATWOOT=chatwoot123
SECRET_KEY_BASE=SUA_SECRET_KEY_BASE_ALEATORIA_AQUI
```

**Gerar chaves aleatórias:**

```bash
# Para AUTHENTICATION_API_KEY
openssl rand -hex 32

# Para SECRET_KEY_BASE
openssl rand -hex 64
```

### 3.3. Configurar Caddyfile (Reverse Proxy + SSL)

```bash
nano Caddyfile
```

**Conteúdo** (ajuste os domínios):

```
# Portal Flask (Domínio Principal)
portalcercargo.com.br {
    reverse_proxy cercargoportal:8000
}

# N8N (Automação)
n8n.portalcercargo.com.br {
    reverse_proxy n8n:5678
}

# Evolution API (WhatsApp)
evo.portalcercargo.com.br {
    reverse_proxy evolution_api:8080
}

# Chatwoot (Suporte - Opcional)
chat.portalcercargo.com.br {
    reverse_proxy chatwoot_app:3000
}
```

---

## 🐳 PARTE 4: Subir Stack Docker

### 4.1. Iniciar Serviços

```bash
cd /opt/cercargoportal

# Subir stack completa
docker compose up -d

# Verificar status
docker compose ps

# Ver logs em tempo real
docker compose logs -f
```

### 4.2. Verificar Serviços Individuais

```bash
# Flask App
docker logs cercargoportal

# N8N
docker logs n8n

# Evolution API
docker logs evolution_api

# Watchtower (Auto-update)
docker logs watchtower

# Caddy (Proxy SSL)
docker logs caddy
```

### 4.3. Aguardar Certificados SSL

⏰ **Aguarde 2-5 minutos** para o Caddy gerar os certificados Let's Encrypt.

Acompanhe os logs:

```bash
docker logs -f caddy
```

Você verá mensagens como:
```
[INFO] Certificate obtained successfully
```

---

## 🔐 PARTE 5: Configurar CI/CD com GitHub Actions

### 5.1. Criar Token do GitHub (GitHub Personal Access Token)

1. Acesse: https://github.com/settings/tokens
2. Clique em **"Generate new token (classic)"**
3. Marque as permissões:
   - ✅ `write:packages`
   - ✅ `read:packages`
   - ✅ `delete:packages`
   - ✅ `repo` (full control)
4. Gere o token e **copie** (exemplo: `ghp_xxxxxxxxxxxx`)

### 5.2. Fazer Login no GHCR no Servidor

```bash
# Fazer login no GitHub Container Registry
docker login ghcr.io -u SEU_USUARIO_GITHUB -p SEU_TOKEN_GITHUB

# Exemplo:
docker login ghcr.io -u systemunique -p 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
```

### 5.3. Criar Credenciais para Watchtower

```bash
# Criar diretório de credenciais
mkdir -p /root/.docker

# Criar arquivo de config
cat > /root/.docker/config.json << 'EOF'
{
  "auths": {
    "ghcr.io": {
      "auth": "AQUI_VAI_O_BASE64_DO_USER:TOKEN"
    }
  }
}
EOF

# Proteger arquivo
chmod 600 /root/.docker/config.json
```

**Como gerar o base64:**

```bash
# No seu computador local (PowerShell ou Linux):
echo -n "seu_usuario:seu_token" | base64

# Exemplo:
echo -n "systemunique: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" | base64
# Resultado: c3lzdGVtdW5pcXVlOmdocF82c3VMcjlYYVJBeTliMFN6UEZHVnd0OGVISWFOMlV0a29X
```

### 5.4. Atualizar docker-compose.yaml com Credenciais

Edite o `docker-compose.yaml` e configure o Watchtower:

```yaml
  watchtower:
    image: containrrr/watchtower
    container_name: watchtower
    restart: unless-stopped
    networks:
      - stack-n8n-net
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /root/.docker:/root/.docker:ro
    command: --interval 300 --cleanup --debug cercargoportal
    environment:
      - WATCHTOWER_LOG_LEVEL=debug
      - HOME=/root
      - REPO_USER=SEU_USUARIO_GITHUB
      - REPO_PASS=SEU_TOKEN_GITHUB
```

### 5.5. Reiniciar Stack

```bash
docker compose down
docker compose up -d
```

---

## 🔄 PARTE 6: Verificar Funcionamento Completo

### 6.1. Testar Acesso aos Serviços

Abra no navegador:

✅ **Portal Principal:** https://portalcercargo.com.br
- Deve mostrar: "Hello World - Portal OnSet"

✅ **N8N:** https://n8n.portalcercargo.com.br
- Interface de automação

✅ **Evolution API:** https://evo.portalcercargo.com.br
- API de WhatsApp

✅ **Chatwoot (opcional):** https://chat.portalcercargo.com.br

### 6.2. Testar GitHub Actions Workflow

No repositório GitHub:

1. Acesse: **Actions** tab
2. Verifique se há uma execução em andamento
3. Se não houver, faça um **push qualquer** para triggerar:

```bash
# No seu computador local
cd seu_projeto_local

# Fazer uma mudança pequena
echo "# Test" >> README.md
git add .
git commit -m "test: trigger ci/cd pipeline"
git push
```

4. Acompanhe a build em: https://github.com/seu_usuario/cercargoportal/actions

### 6.3. Testar Auto-Update com Watchtower

```bash
# No servidor, acompanhe os logs do Watchtower
docker logs -f watchtower
```

Após a build do GitHub Actions completar (~2-3 min), o Watchtower irá:
1. Detectar nova imagem (checa a cada 5 min)
2. Fazer pull da nova imagem
3. Parar o container antigo
4. Iniciar o novo container
5. Remover imagem antiga

Você verá logs como:
```
time="..." level=info msg="Updating container /cercargoportal"
time="..." level=info msg="Session done" Updated=1
```

### 6.4. Verificar Atualização Automática

1. Faça uma mudança no código (ex: `flask_app/templates/index.html`)
2. Commit e push
3. Aguarde ~3-5 minutos
4. Recarregue o site (Ctrl+F5) e veja a mudança aplicada!

---

## 📝 PARTE 7: Comandos Úteis

### Gerenciar Stack

```bash
# Ver status dos containers
docker compose ps

# Ver logs de todos os serviços
docker compose logs -f

# Ver logs de um serviço específico
docker logs -f cercargoportal
docker logs -f n8n
docker logs -f watchtower

# Reiniciar um serviço específico
docker compose restart cercargoportal

# Parar tudo
docker compose down

# Subir tudo
docker compose up -d

# Forçar rebuild (se necessário)
docker compose pull
docker compose up -d --force-recreate
```

### Atualizar Projeto do GitHub

```bash
cd /opt/cercargoportal
git pull origin main
docker compose down
docker compose up -d
```

### Limpar Recursos Docker

```bash
# Remover containers parados
docker container prune -f

# Remover imagens não usadas
docker image prune -a -f

# Remover volumes não usados
docker volume prune -f

# Limpar tudo (CUIDADO!)
docker system prune -a -f --volumes
```

---

## 🛠️ PARTE 8: Troubleshooting

### Problema: Certificados SSL não gerados

**Sintoma:** Site não carrega com HTTPS

**Solução:**
```bash
# Verificar DNS
nslookup seu-dominio.com.br

# Verificar logs do Caddy
docker logs caddy

# Reiniciar Caddy
docker compose restart caddy
```

### Problema: Watchtower não detecta novas imagens

**Sintoma:** Push no GitHub não atualiza o site

**Solução:**
```bash
# Verificar credenciais
docker exec watchtower ls -la /root/.docker/

# Forçar pull manual
docker compose pull cercargoportal
docker compose up -d

# Ver logs do Watchtower
docker logs -f watchtower
```

### Problema: Container não sobe

**Sintoma:** `docker compose ps` mostra container com status "Exited"

**Solução:**
```bash
# Ver logs do container específico
docker logs NOME_DO_CONTAINER

# Verificar arquivo .env
cat .env

# Reiniciar com logs
docker compose up NOME_DO_SERVICO
```

### Problema: Porta já em uso

**Sintoma:** Erro "port is already allocated"

**Solução:**
```bash
# Ver o que está usando a porta
netstat -tulpn | grep :5432
netstat -tulpn | grep :8080

# Matar processo (se necessário)
kill -9 PID_DO_PROCESSO
```

---

## 🔄 PARTE 9: Replicar em Novo Servidor (Resumo Rápido)

Para subir em um **novo servidor** (assumindo que você já tem o projeto configurado):

```bash
# 1. Preparar servidor
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin git

# 2. Configurar DNS (apontar domínio para novo IP)
# Aguardar propagação (5-15 min)

# 3. Clonar projeto
cd /opt
git clone https://github.com/seu_usuario/cercargoportal.git
cd cercargoportal

# 4. Ajustar .env e Caddyfile com NOVOS DOMÍNIOS

# 5. Login GHCR
docker login ghcr.io -u SEU_USUARIO -p SEU_TOKEN

# 6. Criar credenciais Watchtower
mkdir -p /root/.docker
cat > /root/.docker/config.json << 'EOF'
{
  "auths": {
    "ghcr.io": {
      "auth": "SEU_BASE64_AQUI"
    }
  }
}
EOF
chmod 600 /root/.docker/config.json

# 7. Atualizar docker-compose.yaml com credenciais REPO_USER e REPO_PASS

# 8. Subir stack
docker compose up -d

# 9. Aguardar SSL (2-5 min)
docker logs -f caddy

# 10. Testar URLs
curl -I https://seu-novo-dominio.com.br

# ✅ PRONTO!
```

---

## 📊 PARTE 10: Checklist Final

Use este checklist para validar que tudo está funcionando:

### ✅ Servidor
- [ ] Ubuntu 24 LTS atualizado
- [ ] Docker instalado e rodando
- [ ] Docker Compose v2 instalado

### ✅ DNS
- [ ] Domínio principal aponta para IP do servidor
- [ ] Subdomínios (n8n, evo, chat) apontam para IP
- [ ] DNS propagado (nslookup funciona)

### ✅ Projeto
- [ ] Repositório clonado em `/opt/cercargoportal`
- [ ] Arquivo `.env` configurado
- [ ] Caddyfile com domínios corretos

### ✅ Docker Stack
- [ ] Todos os containers rodando (`docker compose ps`)
- [ ] Certificados SSL gerados (Caddy logs)
- [ ] Portal acessível via HTTPS
- [ ] N8N acessível via HTTPS
- [ ] Evolution API acessível via HTTPS

### ✅ CI/CD
- [ ] Token GitHub criado
- [ ] Login GHCR feito no servidor
- [ ] Credenciais Watchtower configuradas
- [ ] GitHub Actions executando builds
- [ ] Watchtower detectando e aplicando updates

### ✅ Testes
- [ ] Push no GitHub triggera build
- [ ] Imagem aparece no GHCR
- [ ] Watchtower faz pull e reinicia container
- [ ] Mudanças aparecem no site (5-10 min)

---

## 🎯 Próximos Passos

Após completar o deploy:

1. **Configurar N8N:**
   - Criar conta admin
   - Configurar workflows de automação

2. **Configurar Evolution API:**
   - Conectar instância WhatsApp
   - Testar envio/recebimento de mensagens

3. **Configurar Chatwoot (opcional):**
   - Criar conta admin
   - Integrar com Evolution API

4. **Monitoramento:**
   - Configurar alertas de uptime
   - Implementar backups automáticos dos volumes

5. **Segurança:**
   - Mover credenciais para `.env` (não commitar)
   - Configurar firewall (UFW)
   - Implementar rate limiting no Caddy

---

## 📞 Contato e Suporte

- **Repositório:** https://github.com/systemunique/cercargoportal
- **Documentação Extra:** Ver pasta `/mds` no projeto

---

**Última atualização:** 19/10/2025
**Versão:** 1.0 - Deploy Production Ready

🎉 **Sucesso no seu deploy!**
