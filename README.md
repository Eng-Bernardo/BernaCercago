# ✅ OnSet Portal - Produção Completa

## 🎯 Stack Completo Funcionando

✅ **Flask Application**
- Hello World - Portal OnSet
- HTML responsivo e moderno
- Gunicorn para produção
- CI/CD automatizado

✅ **Docker & Auto-Deploy**
- Multi-stage builds
- GHCR (GitHub Container Registry)
- Watchtower auto-updates (5 min)
- Docker Compose com 10 serviços

✅ **Serviços Inclusos**
- PostgreSQL 15 (Database)
- Redis (Cache)
- N8N (Automação)
- Evolution API (WhatsApp)
- Chatwoot (Customer Support)
- Caddy (Reverse Proxy + SSL)

✅ **CI/CD Pipeline**
- GitHub Actions automático
- Build e Push para GHCR
- Watchtower deploy 24/7
- Zero-downtime deployment

✅ **Segurança**
- SSL/TLS automático (Let's Encrypt)
- HTTPS em todos os domínios
- Volumes persistentes
- Credenciais seguras

---

## � Documentação

### Para Deploy em Novo Servidor:

1. **[DEPLOY_PRODUCTION.md](./DEPLOY_PRODUCTION.md)** - Guia completo e detalhado (30-40 min)
   - Preparação Ubuntu 24 LTS
   - Configuração DNS
   - Setup Docker
   - CI/CD completo
   - Troubleshooting

2. **[QUICKSTART_REPLICATION.md](./QUICKSTART_REPLICATION.md)** - Guia rápido (15-20 min)
   - Passo a passo resumido
   - Checklist de validação
   - Comandos diretos

3. **[COMMANDS_CHEATSHEET.md](./COMMANDS_CHEATSHEET.md)** - Referência de comandos
   - Docker Compose
   - Git
   - Monitoramento
   - Troubleshooting

---

## 🚀 Deploy Rápido (TL;DR)

### 1️⃣ Preparar Servidor
```bash
ssh root@SEU_IP
apt update && apt upgrade -y
curl -fsSL https://get.docker.com | sh
apt install -y docker-compose-plugin git
```

### 2️⃣ Configurar e Subir
```bash
cd /opt
git clone https://github.com/systemunique/cercargoportal.git
cd cercargoportal

# Editar domínios
nano .env         # Ajustar SERVER_URL, N8N_HOST, etc
nano Caddyfile    # Ajustar domínios

# Login GHCR
docker login ghcr.io -u SEU_USUARIO -p SEU_TOKEN

# Subir stack
docker compose up -d
```

### 3️⃣ Pronto! 🎉
```bash
# Verifique
docker compose ps

# Acesse
https://seu-dominio.com.br
https://n8n.seu-dominio.com.br
https://evo.seu-dominio.com.br
```

**⏰ Tempo total:** 30-40 minutos (incluindo propagação DNS)

---

## 📊 Arquitetura

```
Internet
   ↓
Caddy (Reverse Proxy + SSL Automático)
   ├─ seu-dominio.com.br → flask_app:8000
   ├─ n8n.seu-dominio.com.br → n8n:5678
   ├─ evo.seu-dominio.com.br → evolution_api:8080
   └─ chat.seu-dominio.com.br → chatwoot_app:3000
   ↓
Docker Network (stack-n8n-net)
   ├─ Flask App (Porta 8000)
   ├─ N8N (Porta 5678)
   ├─ Evolution API (Porta 8080)
   ├─ Chatwoot App (Porta 3000)
   ├─ PostgreSQL (Porta 5432)
   └─ Redis (Porta 6379)
```

## 🔄 Como Atualizar

```bash
# No seu PC
git add .
git commit -m "feat: sua mudança"
git push origin main

# GitHub Actions faz build automaticamente
# Watchtower atualiza no servidor
# Pronto em 2-5 minutos! ✨
```

## 📁 Arquivos Importantes

```
cercargoportal/
├── docker-compose.yaml       ← Configuração de serviços
├── Caddyfile                 ← Configuração de reverse proxy
├── .env                      ← Variáveis de ambiente
├── setup-deploy.sh           ← Setup inicial
├── flask_app/
│   ├── Dockerfile            ← Build da imagem
│   ├── app.py                ← Aplicação Flask
│   ├── requirements.txt       ← Dependências Python
│   ├── templates/index.html  ← HTML principal
│   └── .github/workflows/
│       └── build.yml         ← GitHub Actions
├── DEPLOY_AUTOMATION.md      ← Guia completo
├── CI_CD_PIPELINE.md         ← Arquitetura
└── GITHUB_TOKEN_SETUP.md     ← Token setup
```

## 🔐 Segurança

✅ Certificados SSL automáticos (Let's Encrypt)
✅ CORS configurado
✅ Senhas variáveis no .env
✅ Backup de volume Docker
✅ Healthchecks nos containers

## 📈 Monitoramento

```bash
# Ver logs em tempo real
docker logs -f portalunique_app
docker logs -f watchtower
docker logs -f caddy

# Status geral
docker compose ps

# Usar (opcional)
docker stats
```

## 🆘 Suporte Rápido

| Problema | Solução |
|----------|---------|
| N8N não sobe | Verifique permissões: `chown -R 1000:1000 n8n_data` |
| DNS não resolve | Aponte registro A para IP do servidor |
| SSL não funciona | Aguarde 2-5min para Caddy gerar cert |
| Watchtower não atualiza | `docker logs -f watchtower` e `docker login ghcr.io` |
| Porta 80/443 ocupada | `sudo netstat -tlnp \| grep -E ":80\|:443"` |

## 📞 Referências Rápidas

**Arquivos de documentação:**
- `DEPLOY_AUTOMATION.md` - Fluxo completo passo a passo
- `CI_CD_PIPELINE.md` - Arquitetura visual detalhada
- `GITHUB_TOKEN_SETUP.md` - Como gerar token
- `setup-deploy.sh` - Script de automatização

**Links úteis:**
- GitHub Repo: https://github.com/systemunique/cercargoportal
- Container Registry: https://github.com/systemunique/cercargoportal/pkgs/container/cercargoportal
- Domain: portalcercargo.com.br

## ✨ Status Final

```
╔══════════════════════════════════════════╗
║     cercargoportal - PRODUCTION READY ✅     ║
╠══════════════════════════════════════════╣
║ ✅ Código-fonte pronto                   ║
║ ✅ Docker configurado                    ║
║ ✅ CI/CD pipeline ativo                  ║
║ ✅ SSL/TLS automático                    ║
║ ✅ Backup & Restore                      ║
║ ✅ Documentação completa                 ║
║ ✅ Pronto para PRODUCTION! 🚀             ║
╚══════════════════════════════════════════╝

Última atualização: October 19, 2025
Status: 🟢 Production Ready
Maintainer: systemunique
```

## 🎓 Próximas Melhorias (Futuro)

- [ ] Database backups automáticos
- [ ] Email notifications
- [ ] Uptime monitoring
- [ ] Performance analytics
- [ ] A/B testing tools
- [ ] API versioning
- [ ] Rate limiting
- [ ] Caching strategy

## 🙌 Agradecimentos

Stack construída com:
- Flask (Python Web Framework)
- Docker & Docker Compose (Containerization)
- GitHub Actions (CI/CD)
- Caddy (Web Server)
- PostgreSQL (Database)
- Redis (Cache)
- N8N (Automation)
- Evolution API (WhatsApp)
- Chatwoot (Support)

---

**Tudo pronto para seus usuários! 🚀**

Para começar: `bash setup-deploy.sh`
