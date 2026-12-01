# Gym Management API — Sistema de Gestão de Academia

API RESTful desenvolvida para a disciplina de **Programação para a Web II** (Universidade Federal do Piauí — Campus Senador Helvídio Nunes de Barros), com foco em arquitetura de software, pipeline de middlewares, segurança baseada no OWASP ASVS, persistência com migrações, caching, balanceamento de carga e containerização.

---

## 1. Visão Geral e Funcionalidades

O sistema gerencia o fluxo operacional básico de uma academia de ginástica com controle de acesso baseado em papéis (**RBAC**):

* **Administrador (`admin`)**: Cadastro inicial protegido por chave mestra (`ADMIN_REGISTER_KEY`). Responsável por cadastrar e listar treinadores (`trainer`) e alunos (`member`).
* **Treinador (`trainer`)**: Cadastra e consulta fichas de treino vinculadas a alunos específicos.
* **Aluno (`member`)**: Consulta seus próprios treinos (com aceleração via cache) e registra/consulta seu histórico de check-ins (frequência).

---

## 2. Stack Tecnológica

* **Backend**: Python 3.11 + FastAPI + Uvicorn
* **Persistência & Migrações**: PostgreSQL 16 + SQLAlchemy 2.0 + Alembic
* **Cache**: Redis 7
* **Load Balancer & Proxy Reverso**: Nginx (Round Robin entre 2 réplicas da API)
* **Segurança & Validação**: Pydantic v2, Bleach (sanitização XSS), PyJWT (`HS256`), Passlib (`bcrypt`)
* **Frontend**: HTML5 + Vanilla JavaScript (servido via Nginx)
* **Infraestrutura**: Docker e Docker Compose

---

## 3. Arquitetura da Solução

```text
                        ┌──────────────────────┐
                        │   Cliente / Browser  │
                        └──────────┬───────────┘
                                   │ HTTP :80
                        ┌──────────▼───────────┐
                        │        Nginx         │
                        │ (Static + LB /api/)  │
                        └─────┬──────────┬─────┘
                  Round Robin │          │ Round Robin
                 ┌────────────▼─┐      ┌─▼────────────┐
                 │    api_1     │      │    api_2     │
                 │  (FastAPI)   │      │  (FastAPI)   │
                 └──────┬───────┘      └───────┬──────┘
                        │                      │
                 ┌──────▼──────────────────────▼──────┐
                 │                                    │
          ┌──────▼───────┐                    ┌───────▼──────┐
          │   Redis 7    │                    │ PostgreSQL 16│
          │   (Cache)    │                    │ (Persistência)│
          └──────────────┘                    └──────────────┘
```

### Estrutura do Repositório

```text
gym-api/
├── docker-compose.yml        # Orquestração dos serviços (db, redis, migrate, api_1, api_2, nginx)
├── nginx/
│   └── nginx.conf            # Configuração do reverse proxy, frontend estático e upstream LB
├── frontend/
│   ├── index.html            # Login e cadastro inicial de Administrador (com chave mestra)
│   ├── admin.html            # Painel do Administrador (cadastro de treinadores e alunos)
│   ├── trainer.html          # Painel do Treinador (criação de treinos para alunos)
│   ├── member.html           # Painel do Aluno (consulta de treinos e registro de check-in)
│   └── app.js                # Cliente HTTP centralizado com envio de Bearer Token
└── backend/
    ├── Dockerfile
    ├── requirements.txt
    ├── alembic.ini
    ├── alembic/              # Scripts de versionamento do banco de dados
    └── app/
        ├── main.py           # Inicialização FastAPI, middlewares e exception handlers globais
        ├── database.py       # Engine e sessão SQLAlchemy
        ├── models.py         # Modelos ORM (User, Workout, CheckIn)
        ├── schemas.py        # Contratos Pydantic com validação e sanitização
        ├── security.py       # Hashing de senhas e geração/validação de JWT
        ├── cache.py          # Cliente Redis e helpers de TTL/invalidação
        ├── deps.py           # Dependências de autenticação e autorização por papel
        └── routers/
            ├── auth.py       # /auth/register-admin, /auth/login
            ├── users.py      # /users/
            ├── workouts.py   # /workouts/
            └── checkins.py   # /checkins/
```

---

## 4. Pipeline de Middlewares

As requisições passam pelas seguintes camadas, nesta ordem:

1. **Logging e Rastreabilidade (`logging_middleware`)**: Registra método HTTP, rota, código de status, tempo de resposta em milissegundos e injeta o cabeçalho `X-Served-By` (`API-Replica-1` ou `API-Replica-2`) e `X-Content-Type-Options: nosniff`.
2. **Tratamento Padronizado de Erros (`exception_handlers`)**: Intercepta `HTTPException`, `RequestValidationError` e exceções genéricas, devolvendo JSON padronizado (`{"error": true, "code": ..., "message": ...}`) sem vazar *stack traces* ou detalhes internos.
3. **Validação e Sanitização de Entrada (`schemas.py`)**: O Pydantic valida tipos, formatos de e-mail e tamanhos mínimos/máximos, enquanto o `bleach` remove tags HTML e scripts potencialmente maliciosos antes da camada de persistência.
4. **Autenticação (`get_current_user`)**: Extrai e valida a assinatura e expiração do token JWT enviado no cabeçalho `Authorization: Bearer <token>`.
5. **Autorização (`require_role`)**: Verifica se o papel (`role`) do usuário autenticado possui permissão para executar a operação solicitada.

---

## 5. Persistência, Caching e Load Balancing

* **Persistência**: Dados armazenados no PostgreSQL 16 utilizando SQLAlchemy ORM. O versionamento do esquema é gerenciado pelo **Alembic**, executado por um container dedicado (`migrate`) antes da inicialização das réplicas da API.
* **Caching (Cache-Aside)**: Aplicado na consulta de treinos do aluno (`GET /api/workouts/my`) via Redis, com **TTL de 300 segundos (5 minutos)**. Quando um treinador cadastra um novo treino para aquele aluno (`POST /api/workouts/`), ocorre **invalidação explícita** da chave `workouts:member:{member_id}` para evitar dados obsoletos.
* **Load Balancing**: Duas instâncias independentes da API (`api_1` e `api_2`) rodam atrás do **Nginx**, que distribui as requisições para `/api/*` via algoritmo *Round Robin*.

---

## 6. Segurança (OWASP ASVS v5.0.0)

| Área | Requisito Atendido | Implementação no Projeto |
| :--- | :--- | :--- |
| **Autenticação** | Armazenamento seguro de credenciais | Senhas hasheadas com `bcrypt` (salt automático via Passlib) e exigência mínima de 8 caracteres. |
| **Sessão / Tokens** | Tokens assinados e com tempo de vida limitado | Uso de JWT (`HS256`) com claim `exp` (120 minutos) validada a cada requisição protegida. |
| **Controle de Acesso** | Autorização em nível de função e de objeto (RBAC / IDOR) | Restrição por papel via `require_role` e isolamento de dados por ID do token (`/workouts/my`, `/checkins/my`). Cadastro de admin protegido com comparação em tempo constante (`hmac.compare_digest`). |
| **Validação e Sanitização** | Proteção contra injeção e XSS | Queries parametrizadas via SQLAlchemy ORM, validação estrita via Pydantic e sanitização de strings com `bleach`. |
| **Erros e Logging** | Não divulgação de informações sensíveis em falhas | *Exception handlers* globais ocultam detalhes internos do servidor e registram eventos nos logs da aplicação. |

---

## 7. Como Executar Localmente

### Pré-requisitos
* [Docker](https://www.docker.com/) e Docker Compose instalados.

### Passo a passo

1. **Clone o repositório:**
   ```bash
   git clone <URL_DO_REPOSITORIO>
   cd gym-api
   ```

2. **Configure as variáveis de ambiente (opcional):**
   No arquivo `docker-compose.yml`, ajuste se desejar:
   * `SECRET_KEY`: chave de assinatura dos tokens JWT.
   * `ADMIN_REGISTER_KEY`: chave mestra exigida para criar contas de administrador (padrão configurada: `chave-mestra-da-academia-2026`).

3. **Suba todos os serviços com Docker Compose:**
   ```bash
   docker compose up -d --build
   ```

4. **Acesse a aplicação:**
   * **Frontend Web**: [http://localhost](http://localhost)
   * **Documentação Interativa da API (Swagger)**: [http://localhost/api/docs](http://localhost/api/docs)
   * **Healthcheck**: [http://localhost/api/health](http://localhost/api/health)

### Fluxo de Teste Rápido
1. Acesse `http://localhost`, crie um **Administrador** informando a chave mestra e faça login.
2. No painel do Administrador, cadastre um **Treinador** (`trainer`) e um **Aluno** (`member`).
3. Faça login como **Treinador** e crie uma ficha de treino para o aluno cadastrado.
4. Faça login como **Aluno**, visualize o treino (servido via Redis após a primeira leitura) e registre um **Check-in**.
5. Abra o DevTools do navegador (aba *Network*) e observe o cabeçalho de resposta `X-Served-By` alternando entre `API-Replica-1` e `API-Replica-2`.

---

## 8. Endpoints Principais

| Método | Rota | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register-admin` | Público (com chave mestra) | Cadastra um novo administrador |
| `POST` | `/api/auth/login` | Público | Autentica usuário e retorna JWT |
| `POST` | `/api/users/` | `admin` | Cadastra novo treinador ou aluno |
| `GET` | `/api/users/` | `admin`, `trainer` | Lista usuários (aceita filtro `?role=`) |
| `POST` | `/api/workouts/` | `trainer` | Cadastra treino para um aluno e invalida cache |
| `GET` | `/api/workouts/my` | `member` | Lista treinos do aluno autenticado (com cache Redis) |
| `GET` | `/api/workouts/` | `trainer`, `admin` | Lista todos os treinos cadastrados |
| `POST` | `/api/checkins/` | `member` | Registra check-in (frequência) do aluno |
| `GET` | `/api/checkins/my` | `member` | Consulta histórico de check-ins do aluno |