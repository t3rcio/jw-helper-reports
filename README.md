# JWHelper — Relatórios de Serviço de Campo

Aplicação web progressiva (**PWA em JavaScript Vanilla**) integrada a uma API **Python FastAPI + PostgreSQL** em **Docker**, projetada para facilitar o envio mensal do relatório de serviço de campo (inspirado no formulário `S-4-T`), com foco em **acessibilidade para idosos** e **carregamento leve em redes 3G/4G**.

## Funcionalidades

- **Formulário Público Acessível (PWA)**:
  - Tipografia ampla, alto contraste, botões grandes e linguagem simples.
  - Seleção automática do mês e ano pelo `Date` do navegador, com opção de escolher meses anteriores.
  - Validação obrigatória de **nome e sobrenome** (evita homônimos).
  - Seleção de modalidade/perfil (`Publicador`, `Pioneiro Auxiliar`, `Pioneiro Regular`, `Pioneiro Especial`, `Missionário em Campo`) — campo de horas exibido apenas para perfis que relatam horas.
  - Controles fáceis (`−` / `+`) para quantidade de estudos bíblicos.
  - Tela acolhedora de confirmação com emoji de gratidão após o envio.
  - Service Worker (`sw.js`) e `manifest.json` para instalação e carregamento ágil em 3G/4G.
- **Backend FastAPI + PostgreSQL**:
  - Banco de dados `relatorios` com tabela `relatorios` contendo `nome`, `mes`, `ano`, `saiu_no_campo`, `horas`, `estudos`, `modalidade`, `observacoes` e `created_at`.
  - Agendador automático (`APScheduler`) configurado para enviar o relatório consolidado por e-mail todo mês nos **dias 18 e 19** (com PDF em anexo).
- **Relatório Consolidado em PDF**:
  - Dividido por seções de perfil (`Publicadores`, `Pioneiros Auxiliares`, `Pioneiros Regulares`, `Pioneiros Especiais`, `Missionários em Campo`).
  - Somatórios por seção (quantidade de usuários, saíram no campo, total de horas e total de estudos) e resumo geral.
- **Backoffice Administrativo (`/backoffice`)**:
  - Área restrita autenticada por usuário e senha (JWT).
  - Grid paginado com filtros por **mês**, **ano**, **perfil** e busca por **nome**.
  - Edição/exclusão de registros, download do PDF consolidado, disparo manual de e-mail, histórico de envios e gerenciamento de administradores que recebem os relatórios.

## Estrutura do Projeto

```text
jwhelper-app/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── db/
│   └── init.sql
├── nginx/
│   └── nginx.conf
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   └── tests/
└── frontend/
    ├── index.html
    ├── backoffice.html
    ├── manifest.json
    ├── sw.js
    ├── css/
    ├── js/
    └── icons/
```

## Como executar com Docker

1. Entre na pasta `jwhelper-app` e crie o arquivo `.env` a partir do exemplo:

```bash
cd jwhelper-app
cp .env.example .env
```

2. Ajuste no `.env` as credenciais do banco, `JWT_SECRET_KEY`, `INITIAL_ADMIN_*` e suas configurações de SMTP (para desenvolvimento local, o serviço `mailpit` já vem configurado).

3. Suba os containers:

```bash
docker compose up -d --build
```

4. Acesse os serviços:
   - **Formulário Público (PWA)**: http://localhost:8080
   - **Backoffice**: http://localhost:8080/backoffice
   - **API Docs (Swagger)**: http://localhost:8000/docs
   - **Mailpit (Caixa de entrada de testes)**: http://localhost:8025

## Executando os testes do backend

```bash
cd jwhelper-app/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Deploy automático (GitHub Actions)

O workflow [.github/workflows/deploy.yml](.github/workflows/deploy.yml) executa os testes do backend e faz deploy automático via SSH para `/root/apps/jw-helper-reports` em `projetostk.vps-kinghost.net` a cada push nas branches `main` ou `master`.

Configure em **Settings → Secrets and variables → Actions** no GitHub:

- `VPS_SSH_KEY` *(obrigatório)*: chave privada SSH com acesso ao usuário no servidor (cuja chave pública esteja em `/root/.ssh/authorized_keys`).
- `VPS_HOST` *(opcional, padrão `projetostk.vps-kinghost.net`)*: endereço do servidor.
- `VPS_USER` *(opcional, padrão `root`)*: usuário SSH.
- `VPS_PORT` *(opcional, padrão `22`)*: porta SSH.

Na primeira execução, o workflow cria `/root/apps`, clona o repositório em `/root/apps/jw-helper-reports`, cria `.env` a partir de `.env.example` (caso ainda não exista) e sobe os containers com `docker compose up -d --build`.

## Submetendo ao GitHub

```bash
cd jwhelper-app
git init
git add .
git commit -m "feat: estrutura inicial do JWHelper (PWA + FastAPI + Postgres + Docker)"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/jwhelper-app.git
git push -u origin main
```
