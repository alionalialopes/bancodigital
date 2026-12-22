# Banco Digital Simplificado (Equipe 42)

**Tema:** Banco digital: API REST de clientes, contas, transações (extrato) e cartões, feita com Django e Django REST Framework, usando MySQL 8.0 no Docker.

## Integrantes e contribuições

Contribuições de cada integrante.

| Integrante | Entrega 1 | Entrega 2 |
|---|---|---|
| Alionália Sharlon Maciel Batista Ramos Lopes (líder) | Estrutura inicial do projeto, primeiros models `Cliente` e `Conta`, primeiras views, CRUD de clientes, chave estrangeira entre conta e cliente e README | `docker-compose.yml`, inclusão de `mysqlclient` e `python-dotenv`, primeira configuração do MySQL no `settings.py`, primeira conexão no DBeaver e novos campos do cliente |
| Tcheul's Layra Varão da Silva | Ajuste do model `Conta` ao tema, serializers, `ContaViewSet`, filtros, ações `depositar` e `sacar`, resumo, admin, testes, README e coleção do Postman | `.env.example` e script do banco de testes, conexão lendo o `.env`, models das 3 entidades, migration, admin, serializers, viewsets, erro 409, testes, dados de exemplo, coleção do Postman, correções da avaliação da Entrega 1, README e prints do DBeaver |
| Jamille Sophia Oliveira Garcez | Primeiros testes da API: listagem (200), conta inexistente (404) e dados inválidos (400) | |
| Joene Eduarda Costa Mendonça | | |
| Carlos Alexandre Soares Camara | | |

## Descrição do problema
Bancos digitais precisam de um sistema simples para cadastrar clientes, abrir contas e registrar as movimentações.
Na **Entrega 1**, a API tinha o CRUD de contas, os depósitos e os saques, com estas regras: saldo nunca negativo, número de conta único e bloqueio de operações em contas inativas.
Na **Entrega 2**, o banco passou a ser o **MySQL** rodando no **Docker** e o modelo ganhou três entidades ligadas à conta:

- **Cliente**: o titular passa a ser um cadastro completo, com CPF e e-mail únicos.
- **Transacao**: cada depósito ou saque fica registrado. É o extrato da conta.
- **Cartao**: cartões de débito ou crédito vinculados a uma conta. Só números fictícios; o CVV não é guardado.

## Tecnologias
- Python 3.12+, Django 5.2 LTS e Django REST Framework 3.18 (o Django 6.1 exige MySQL 8.4, por isso o 5.2)
- MySQL 8.0 em Docker (Docker Compose)
- `mysqlclient` (driver do MySQL) e `python-dotenv` (lê o arquivo `.env`)

## Como rodar do zero

Pré-requisitos: Python 3.12+, Git e Docker Desktop **aberto**.

```bash
# 1. Clonar o repositório e entrar na pasta
git clone https://github.com/alionalialopes/bancodigital.git
cd bancodigital

# 2. Criar o .env a partir do modelo e trocar as senhas e a SECRET_KEY
cp .env.example .env              # Windows (PowerShell): Copy-Item .env.example .env

# 3. Subir o MySQL no Docker e esperar o status "healthy"
docker compose up -d
docker compose ps

# 4. Criar e ativar o ambiente virtual
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 5. Instalar as dependências
pip install -r requirements.txt

# 6. Criar as tabelas no MySQL
python manage.py migrate

# 7. (Opcional) Carregar dados de exemplo
python manage.py loaddata dados_exemplo

# 8. Criar um superusuário para o admin
python manage.py createsuperuser

# 9. Rodar o servidor
python manage.py runserver
```

- API: <http://127.0.0.1:8000/api/>
- Admin: <http://127.0.0.1:8000/admin/>
- Testes automatizados: `python manage.py test`

> **Porta 3306 ocupada?** Se o MySQL já estiver instalado na máquina, troque `MYSQL_PORT` e `DB_PORT` para `3307` no `.env`.

### Variáveis de ambiente (`.env`)

O mesmo arquivo serve ao Docker Compose e ao Django. O `.env` está no `.gitignore`. No repositório só fica o `.env.example`, sem senhas reais.

| Variável | Usada por | Para que serve |
|---|---|---|
| `MYSQL_ROOT_PASSWORD` | Docker | Senha do `root`. Usada só dentro do container, nunca pela aplicação |
| `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | Docker | Banco e usuário criados na primeira subida |
| `MYSQL_PORT` | Docker | Porta do computador ligada à porta 3306 do container |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Django | Conexão em `DATABASES` no `settings.py` |
| `SECRET_KEY` | Django | Chave secreta do Django. Gere uma com `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | Django | `True` no desenvolvimento |

Nas senhas e na chave, use só letras, números, `-` e `_`. Os caracteres `#`, espaço e aspas são lidos de formas diferentes pelo Docker e por alguns editores.

A aplicação usa o usuário `desafio_user`, não o `root`. O script `docker/init/01-permissao-testes.sh` roda na primeira subida e dá a esse usuário acesso ao banco `test_desafio_db`, que o `python manage.py test` cria.

## Diagrama ER

```mermaid
erDiagram
    CLIENTE ||--o{ CONTA : "possui"
    CONTA ||--o{ TRANSACAO : "registra"
    CONTA ||--o{ CARTAO : "tem"

    CLIENTE {
        bigint id PK
        varchar nome
        varchar cpf UK
        date data_nascimento
        varchar email UK
        varchar telefone
    }
    CONTA {
        bigint id PK
        bigint cliente_id FK
        varchar numero_conta UK
        decimal saldo
        varchar tipo
        bool ativa
        datetime criada_em
    }
    TRANSACAO {
        bigint id PK
        bigint conta_id FK
        varchar tipo
        decimal valor
        datetime data_hora
        decimal saldo_apos
        varchar descricao
    }
    CARTAO {
        bigint id PK
        bigint conta_id FK
        varchar numero UK
        date validade
        varchar tipo
        decimal limite
        bool bloqueado
    }
```

## Entidades e relacionamentos

| Entidade | Campos | Únicos | Relacionamento | `on_delete` | Motivo |
|---|---|---|---|---|---|
| **Cliente** | `nome`, `cpf`, `data_nascimento`, `email`, `telefone` | `cpf`, `email` | Nenhuma FK | - | É o "pai" das contas |
| **Conta** | `numero_conta`, `saldo`, `tipo` (corrente/poupanca), `ativa`, `criada_em` | `numero_conta` | `cliente` → Cliente (N:1), `related_name="contas"` | `PROTECT` | Um cliente com contas não pode sumir, senão as contas ficariam sem titular |
| **Transacao** | `tipo` (deposito/saque/transferencia), `valor`, `data_hora`, `saldo_apos`, `descricao` (opcional) | - | `conta` → Conta (N:1), `related_name="transacoes"` | `PROTECT` | O extrato é histórico financeiro e não pode ser apagado junto com a conta |
| **Cartao** | `numero`, `validade`, `tipo` (debito/credito), `limite`, `bloqueado` | `numero` | `conta` → Conta (N:1), `related_name="cartoes"` | `PROTECT` | Não se apaga uma conta com cartões emitidos: o cartão precisa ser tratado antes |

Regras extras no banco (`CheckConstraint`): `saldo >= 0` na conta, `valor > 0` na transação e `limite >= 0` no cartão.
Índice `transacao_extrato_idx` (`conta`, `data_hora`): deixa rápida a consulta do extrato de uma conta em ordem de data.

Apagar um registro que está em uso devolve **409 Conflict** em vez de erro 500:

```json
{ "detail": "Não é possível apagar: este registro está em uso por contas." }
```

## Prints do DBeaver

Conexão no DBeaver: MySQL, host `127.0.0.1`, porta do `.env`, banco `desafio_db`, usuário `desafio_user`.
Em **Driver properties**, defina `allowPublicKeyRetrieval=true`.

**Tabelas criadas**

![Tabelas no DBeaver](docs/dbeaver_tabelas.png)

**Diagrama (View Diagram)**

![Diagrama no DBeaver](docs/dbeaver_diagrama.png)

## Endpoints

Base: `http://127.0.0.1:8000`

### Contas (recurso principal)

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/contas/` | Lista contas (paginado, 10 por página) | 200, 400 |
| POST | `/api/contas/` | Cria conta para um cliente existente | 201, 400 |
| GET | `/api/contas/{id}/` | Detalha uma conta | 200, 404 |
| PUT | `/api/contas/{id}/` | Atualiza todos os campos (o saldo não muda por aqui) | 200, 400, 404 |
| PATCH | `/api/contas/{id}/` | Atualiza campos parciais (enviar outro saldo dá 400) | 200, 400, 404 |
| DELETE | `/api/contas/{id}/` | Remove a conta | 204, 404, 409 |
| POST | `/api/contas/{id}/depositar/` | Deposita e registra uma transação | 200, 400, 404 |
| POST | `/api/contas/{id}/sacar/` | Saca (não pode passar do saldo) e registra uma transação | 200, 400, 404 |
| GET | `/api/contas/resumo/` | Totais do banco e totais por tipo de conta | 200, 405 |

Filtros: `?cliente=1` (pela relação), `?tipo=corrente|poupanca`, `?ativa=true|false`, `?search=` (nome do cliente, CPF ou número da conta) e `?ordering=saldo|criada_em|cliente__nome` (`-` para ordem decrescente).
Os filtros valem só na listagem. No detalhe e nas ações, a conta é buscada só pelo id.

**Regra do saldo:** o saldo é informado só na criação (saldo inicial). Depois, ele só muda por `depositar`, `sacar` ou `POST /api/transacoes/`, e cada mudança fica registrada no extrato. Um PUT ou PATCH com outro valor de saldo devolve 400.

### Clientes

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/clientes/` | Lista clientes (`?search=` nome, CPF ou e-mail) | 200 |
| POST | `/api/clientes/` | Cria cliente | 201, 400 |
| GET | `/api/clientes/{id}/` | Detalha um cliente | 200, 404 |
| PUT / PATCH | `/api/clientes/{id}/` | Atualiza o cliente | 200, 400, 404 |
| DELETE | `/api/clientes/{id}/` | Remove o cliente (só se não tiver contas) | 204, 404, 409 |

### Transações (extrato)

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/transacoes/` | Lista transações (`?conta=1`, `?tipo=deposito`) | 200 |
| POST | `/api/transacoes/` | Registra depósito ou saque e atualiza o saldo | 201, 400 |
| GET | `/api/transacoes/{id}/` | Detalha uma transação | 200, 404 |
| PUT / PATCH / DELETE | `/api/transacoes/{id}/` | Não permitido: o extrato não pode ser alterado | 405 |

### Cartões

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/api/cartoes/` | Lista cartões (`?conta=1`, `?bloqueado=true`) | 200 |
| POST | `/api/cartoes/` | Cria cartão para uma conta | 201, 400 |
| GET | `/api/cartoes/{id}/` | Detalha um cartão | 200, 404 |
| PUT / PATCH | `/api/cartoes/{id}/` | Atualiza (ex.: bloquear) | 200, 400, 404 |
| DELETE | `/api/cartoes/{id}/` | Remove o cartão | 204, 404 |

## Exemplos de requisição e resposta

### POST `/api/clientes/`
```json
{
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "data_nascimento": "1990-05-10",
  "email": "maria@exemplo.com",
  "telefone": "11912345678"
}
```
Resposta `201 Created`:
```json
{
  "id": 1,
  "nome": "Maria Silva",
  "cpf": "12345678901",
  "data_nascimento": "1990-05-10",
  "email": "maria@exemplo.com",
  "telefone": "11912345678"
}
```
CPF repetido, `400 Bad Request`:
```json
{ "cpf": ["Já existe um cliente com este CPF."] }
```

### POST `/api/contas/` (com a chave estrangeira `cliente`)
```json
{
  "cliente": 1,
  "numero_conta": "0000001",
  "saldo": "100.00",
  "tipo": "corrente"
}
```
Resposta `201 Created`:
```json
{
  "id": 1,
  "cliente": 1,
  "cliente_nome": "Maria Silva",
  "numero_conta": "0000001",
  "saldo": "100.00",
  "tipo": "corrente",
  "ativa": true,
  "criada_em": "2026-12-14T15:20:31.123456-03:00"
}
```
Cliente inexistente, `400 Bad Request`:
```json
{ "cliente": ["Cliente com id 99 não existe."] }
```

### GET `/api/contas/?cliente=1` (filtro pela relação)
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "cliente": 1,
      "cliente_nome": "Maria Silva",
      "numero_conta": "0000001",
      "saldo": "100.00",
      "tipo": "corrente",
      "ativa": true,
      "criada_em": "2026-12-14T15:20:31.123456-03:00"
    }
  ]
}
```

### POST `/api/contas/1/depositar/`
```json
{ "valor": "50.00", "descricao": "Salário" }
```
Resposta `200 OK`, com a transação criada:
```json
{
  "mensagem": "Depósito realizado com sucesso.",
  "conta": {
    "id": 1,
    "cliente": 1,
    "cliente_nome": "Maria Silva",
    "numero_conta": "0000001",
    "saldo": "150.00",
    "tipo": "corrente",
    "ativa": true,
    "criada_em": "2026-12-14T15:20:31.123456-03:00"
  },
  "transacao": {
    "id": 1,
    "conta": 1,
    "tipo": "deposito",
    "valor": "50.00",
    "data_hora": "2026-12-14T15:21:02.654321-03:00",
    "saldo_apos": "150.00",
    "descricao": "Salário"
  }
}
```
Saque maior que o saldo em `POST /api/contas/1/sacar/`, `400 Bad Request`:
```json
{ "detail": "Saldo insuficiente. Saldo atual: R$ 150.00." }
```

### POST `/api/transacoes/`
```json
{ "conta": 1, "tipo": "saque", "valor": "30.00", "descricao": "Mercado" }
```
Resposta `201 Created`. O saldo da conta é atualizado:
```json
{
  "id": 2,
  "conta": 1,
  "tipo": "saque",
  "valor": "30.00",
  "data_hora": "2026-12-14T15:22:10.000000-03:00",
  "saldo_apos": "120.00",
  "descricao": "Mercado"
}
```
`DELETE /api/transacoes/2/` responde `405 Method Not Allowed`:
```json
{ "detail": "Método \"DELETE\" não é permitido." }
```

### POST `/api/cartoes/`
```json
{
  "conta": 1,
  "numero": "4000000000000001",
  "validade": "2030-12-31",
  "tipo": "credito",
  "limite": "2000.00"
}
```
Resposta `201 Created`:
```json
{
  "id": 1,
  "conta": 1,
  "numero": "4000000000000001",
  "validade": "2030-12-31",
  "tipo": "credito",
  "limite": "2000.00",
  "bloqueado": false
}
```

### DELETE de registro em uso, `409 Conflict`
`DELETE /api/clientes/1/` (cliente com conta):
```json
{ "detail": "Não é possível apagar: este registro está em uso por contas." }
```
`DELETE /api/contas/1/` (conta com transações e cartões):
```json
{ "detail": "Não é possível apagar: este registro está em uso por cartões e transações." }
```

### GET `/api/contas/resumo/`
Usa `aggregate` para os totais e `values().annotate()` (GROUP BY) para os totais por tipo:
```json
{
  "total_clientes": 1,
  "total_contas": 1,
  "contas_ativas": 1,
  "contas_inativas": 0,
  "saldo_total": "120.00",
  "por_tipo": [
    { "tipo": "corrente", "quantidade": 1, "saldo_total": "120.00" }
  ],
  "total_transacoes": 2,
  "total_cartoes": 1
}
```

## Backup e restauração (mysqldump)

```bash
# Backup: gera o arquivo dentro do container e copia para a pasta do projeto
docker exec mysql-desafio sh -c 'mysqldump --no-tablespaces -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE" > /tmp/backup.sql'
docker cp mysql-desafio:/tmp/backup.sql ./backup.sql

# Restauração: copia o arquivo para o container e executa
docker cp ./backup.sql mysql-desafio:/tmp/backup.sql
docker exec mysql-desafio sh -c 'mysql -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE" < /tmp/backup.sql'
```

Os arquivos `backup*.sql` estão no `.gitignore`.

## Coleção de requisições

A coleção do Postman está em [`postman/bancodigital.postman_collection.json`](postman/bancodigital.postman_collection.json).
Para usar: no Postman, clique em **Import** e selecione o arquivo. Com o servidor rodando e o banco vazio, execute as requisições na ordem (**Run collection**).

## Testes automatizados

O arquivo `contas/tests.py` tem 50 testes. Eles cobrem:
- o CRUD das contas e os erros 400, 404 e 405;
- os filtros, incluindo `?cliente=`, que valem só na listagem;
- o saldo, que não muda por PUT nem PATCH;
- o depósito e o saque, que criam transações;
- o erro 409 ao apagar registros em uso;
- as validações de cliente (CPF e e-mail únicos), transação e cartão.

Os testes rodam no MySQL, num banco temporário `test_desafio_db`.

```bash
python manage.py test
```

## Prints da Entrega 1 (Postman)

![Criar conta](telas/criar_conta.png)
![Listar contas](telas/lista_contas.png)
![Criar cliente](telas/criar_cliente.png)
![Listar clientes](telas/lista_cliente.png)
![Remover cliente](telas/remover_cliente.png)
