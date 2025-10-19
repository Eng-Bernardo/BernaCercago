# 📋 Cheatsheet - Comandos Essenciais
## Referência Rápida de Comandos

---

## 🔧 Preparação do Servidor

```bash
# Atualizar sistema
apt update && apt upgrade -y

# Instalar Docker
curl -fsSL https://get.docker.com | sh

# Instalar Docker Compose
apt install -y docker-compose-plugin git

# Verificar instalações
docker --version
docker compose version
git --version
```

---

## 🌐 Configuração DNS

```bash
# Testar resolução DNS
nslookup seu-dominio.com.br
nslookup n8n.seu-dominio.com.br
nslookup evo.seu-dominio.com.br

# Testar conectividade HTTP
curl -I http://seu-dominio.com.br

# Testar conectividade HTTPS
curl -I https://seu-dominio.com.br
```

---

## 📦 Git & Projeto

```bash
# Clonar projeto
cd /opt
git clone https://github.com/systemunique/cercargoportal.git
cd cercargoportal

# Atualizar do GitHub
git pull origin main

# Ver status
git status

# Ver últimos commits
git log --oneline -10

# Ver mudanças
git diff
```

---

## 🐳 Docker Compose

```bash
# Subir stack completo
docker compose up -d

# Parar stack
docker compose down

# Reiniciar stack
docker compose restart

# Ver status dos containers
docker compose ps

# Ver logs de todos os serviços
docker compose logs -f

# Ver logs de serviço específico
docker compose logs -f cercargoportal
docker compose logs -f n8n
docker compose logs -f watchtower
docker compose logs -f caddy

# Reiniciar serviço específico
docker compose restart cercargoportal

# Forçar rebuild
docker compose up -d --force-recreate

# Forçar pull de novas imagens
docker compose pull
docker compose up -d
```

---

## 🔍 Docker - Comandos Individuais

```bash
# Listar containers rodando
docker ps

# Listar todos os containers
docker ps -a

# Ver logs de container
docker logs -f NOME_DO_CONTAINER
docker logs --tail 100 NOME_DO_CONTAINER

# Entrar em container (shell)
docker exec -it NOME_DO_CONTAINER sh
docker exec -it NOME_DO_CONTAINER bash

# Inspecionar container
docker inspect NOME_DO_CONTAINER

# Ver uso de recursos
docker stats

# Parar container
docker stop NOME_DO_CONTAINER

# Remover container
docker rm NOME_DO_CONTAINER

# Remover container forçado
docker rm -f NOME_DO_CONTAINER
```

---

## 🖼️ Docker - Imagens

```bash
# Listar imagens
docker images

# Remover imagem
docker rmi NOME_DA_IMAGEM

# Pull de imagem
docker pull ghcr.io/systemunique/cercargoportal:latest

# Ver histórico da imagem
docker history NOME_DA_IMAGEM

# Limpar imagens não usadas
docker image prune -a -f
```

---

## 🔐 Docker - Login GHCR

```bash
# Login no GitHub Container Registry
docker login ghcr.io -u SEU_USUARIO -p SEU_TOKEN

# Logout
docker logout ghcr.io

# Ver credenciais armazenadas
cat /root/.docker/config.json

# Criar credenciais Watchtower
mkdir -p /root/.docker
cat > /root/.docker/config.json << 'EOF'
{
  "auths": {
    "ghcr.io": {
      "auth": "BASE64_AQUI"
    }
  }
}
EOF
chmod 600 /root/.docker/config.json

# Gerar base64 (Linux/Mac)
echo -n "usuario:token" | base64

# Gerar base64 (PowerShell)
[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes("usuario:token"))
```

---

## 🔄 Watchtower

```bash
# Ver logs do Watchtower
docker logs -f watchtower

# Ver última execução
docker logs --tail 50 watchtower

# Forçar checagem agora (reiniciar container)
docker restart watchtower

# Ver configuração
docker inspect watchtower | grep -A 10 Env
```

---

## 🌐 Caddy (SSL/TLS)

```bash
# Ver logs do Caddy
docker logs -f caddy

# Ver certificados
docker exec caddy ls -la /data/caddy/certificates/

# Forçar renovação de certificados (reiniciar)
docker restart caddy

# Ver configuração do Caddy
cat Caddyfile

# Testar sintaxe do Caddyfile
docker exec caddy caddy validate --config /etc/caddy/Caddyfile
```

---

## 🗄️ PostgreSQL

```bash
# Conectar no PostgreSQL
docker exec -it postgres psql -U onset -d evolution

# Dentro do psql:
\l              # Listar databases
\c evolution    # Conectar em database
\dt             # Listar tabelas
\q              # Sair

# Backup database
docker exec postgres pg_dump -U onset evolution > backup.sql

# Restaurar database
cat backup.sql | docker exec -i postgres psql -U onset evolution
```

---

## 📊 Monitoramento

```bash
# Ver uso de recursos em tempo real
docker stats

# Ver tamanho dos volumes
docker system df -v

# Ver logs de sistema
journalctl -u docker -f

# Ver uso de disco
df -h

# Ver uso de memória
free -h

# Ver processos
top
htop

# Ver portas em uso
netstat -tulpn
ss -tulpn
```

---

## 🧹 Limpeza

```bash
# Remover containers parados
docker container prune -f

# Remover imagens não usadas
docker image prune -a -f

# Remover volumes não usados
docker volume prune -f

# Remover networks não usadas
docker network prune -f

# Limpar tudo (CUIDADO!)
docker system prune -a -f --volumes

# Ver espaço ocupado
docker system df
```

---

## 🔧 Edição de Arquivos

```bash
# Editar com nano
nano arquivo.txt

# Salvar: Ctrl+O, Enter
# Sair: Ctrl+X

# Editar com vi/vim
vi arquivo.txt

# Entrar em modo de edição: i
# Sair do modo de edição: Esc
# Salvar e sair: :wq
# Sair sem salvar: :q!

# Ver conteúdo
cat arquivo.txt

# Ver conteúdo paginado
less arquivo.txt
more arquivo.txt

# Ver primeiras linhas
head -n 20 arquivo.txt

# Ver últimas linhas
tail -n 20 arquivo.txt

# Ver em tempo real
tail -f arquivo.txt
```

---

## 🔍 Busca e Filtros

```bash
# Buscar em logs
docker logs cercargoportal | grep erro
docker logs cercargoportal | grep -i error

# Buscar arquivos
find /opt/cercargoportal -name "*.py"

# Buscar texto em arquivos
grep -r "texto" /opt/cercargoportal

# Contar linhas
wc -l arquivo.txt

# Ordenar
sort arquivo.txt

# Remover duplicados
sort arquivo.txt | uniq
```

---

## 🌍 Rede

```bash
# Testar conectividade
ping -c 4 google.com

# Testar porta
nc -zv localhost 8080
telnet localhost 8080

# Ver rotas
ip route

# Ver interfaces de rede
ip addr
ifconfig

# Testar DNS
dig seu-dominio.com.br
nslookup seu-dominio.com.br

# Curl com headers
curl -I https://seu-dominio.com.br
curl -v https://seu-dominio.com.br
```

---

## 🔐 Permissões e Usuários

```bash
# Ver permissões
ls -la

# Mudar permissões
chmod 644 arquivo.txt
chmod 755 script.sh
chmod 600 config.json

# Mudar dono
chown root:root arquivo.txt
chown -R root:root /opt/cercargoportal

# Ver usuário atual
whoami

# Ver grupos
groups

# Adicionar usuário ao grupo docker
usermod -aG docker usuario
```

---

## ⚡ Atalhos Úteis

```bash
# Histórico de comandos
history

# Repetir último comando
!!

# Repetir comando 123 do histórico
!123

# Buscar no histórico
Ctrl+R

# Limpar tela
clear
# ou Ctrl+L

# Cancelar comando
Ctrl+C

# Fim de arquivo (EOF)
Ctrl+D

# Autocompletar
Tab

# Comando anterior
Seta para cima

# Ir para início da linha
Ctrl+A

# Ir para fim da linha
Ctrl+E
```

---

## 🔄 Workflow CI/CD

```bash
# Ver workflows no GitHub
# https://github.com/seu-usuario/cercargoportal/actions

# Forçar trigger de build (qualquer commit)
echo "# Trigger" >> README.md
git add .
git commit -m "ci: trigger build"
git push

# Ver imagens no GHCR
# https://github.com/seu-usuario?tab=packages

# Forçar pull de nova imagem
docker compose pull cercargoportal
docker compose up -d

# Ver última build
docker images | grep cercargoportal
```

---

## 🚨 Troubleshooting

```bash
# Problema: Container não sobe
docker logs NOME_DO_CONTAINER
docker compose logs NOME_DO_SERVICO

# Problema: Porta em uso
netstat -tulpn | grep :8080
kill -9 PID

# Problema: DNS não resolve
nslookup seu-dominio.com.br 8.8.8.8
dig seu-dominio.com.br

# Problema: SSL não gera
docker logs caddy
docker restart caddy

# Problema: Sem espaço em disco
df -h
docker system prune -a -f --volumes

# Problema: Memória cheia
free -h
docker stats
docker compose restart

# Problema: Container travado
docker restart NOME_DO_CONTAINER
docker rm -f NOME_DO_CONTAINER
docker compose up -d

# Ver erros do Docker daemon
journalctl -u docker -f
systemctl status docker
```

---

## 📝 Variáveis de Ambiente

```bash
# Ver todas as variáveis
env

# Ver variável específica
echo $HOME
echo $PATH

# Definir variável temporária
export MINHA_VAR="valor"

# Definir variável permanente
echo 'export MINHA_VAR="valor"' >> ~/.bashrc
source ~/.bashrc

# Ver .env do projeto
cat /opt/cercargoportal/.env

# Editar .env
nano /opt/cercargoportal/.env
```

---

## 🎯 Comandos do Projeto OnSet

```bash
# Setup completo (primeira vez)
cd /opt
git clone https://github.com/systemunique/cercargoportal.git
cd cercargoportal
docker compose up -d

# Atualizar projeto
cd /opt/cercargoportal
git pull origin main
docker compose down
docker compose up -d

# Ver status completo
cd /opt/cercargoportal
docker compose ps
docker logs cercargoportal --tail 50
docker logs watchtower --tail 50
docker logs caddy --tail 50

# Reiniciar tudo
cd /opt/cercargoportal
docker compose restart

# Forçar atualização da imagem
cd /opt/cercargoportal
docker compose pull cercargoportal
docker compose up -d

# Ver logs de todos os serviços
cd /opt/cercargoportal
docker compose logs -f

# Backup completo (volumes)
docker compose down
tar -czf backup-$(date +%Y%m%d).tar.gz \
  /var/lib/docker/volumes/cercargoportal_*
docker compose up -d
```

---

## 🔑 Gerar Chaves Aleatórias

```bash
# Para AUTHENTICATION_API_KEY (32 bytes)
openssl rand -hex 32

# Para SECRET_KEY_BASE (64 bytes)
openssl rand -hex 64

# Para senhas (aleatória)
openssl rand -base64 32

# UUID
uuidgen
```

---

**💡 Dica:** Adicione esta página aos favoritos do seu navegador!

**📌 Atalho:** Ctrl+F para buscar comando específico nesta página
