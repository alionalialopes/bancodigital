# Banco Digital Simplificado (Equipe 42)

**Tema:** Banco digital — API REST de contas bancárias e clientes (Django + Django REST Framework).

## Integrantes
- ALIONALIA SHARLON MACIEL BATISTA RAMOS LOPES
- JOENE EDUARDA COSTA MENDONÇA
- TCHEUL'S LAYRA VARÃO DA SILVA
- JAMILLE SOPHIA OLIVEIRA GARCEZ

## Descrição do Problema
Bancos digitais precisam de um sistema simples para cadastrar clientes e abrir contas com os dados básicos de acesso.
Esta API permite criar, consultar, atualizar e remover contas (corrente ou poupança) e clientes,
além de fazer depósitos e saques: saldo nunca negativo, número de conta único,
CPF com 11 dígitos e bloqueio de operações em contas inativas.
Também há uma rota de resumo com os totais do banco.

## Como instalar e rodar

Pré-requisito: Python 3.12+ instalado.

```bash
# 1. Clonar o repositório e entrar na pasta
git clone https://github.com/alionalialopes/bancodigital.git
cd bancodigital

# 2. Criar e ativar o ambiente virtual
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Instalar as dependências
pip install django -r requirements.txt

# 4. Criar o banco de dados (SQLite)
python manage.py migrate

# 5. Rodar o servidor
python manage.py runserver
```

- API: <http://127.0.0.1:8000/api/>
- Testes automatizados: `python manage.py test`

## Endpoints

Base: `http://localhost:8000/api`

### Contas

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/contas/` | Lista contas (paginado, 10 por página) | 200 |
| POST | `/contas/` | Cria conta e cliente | 201, 400 |
| GET | `/contas/{id}/` | Detalha uma conta | 200, 404 |
| PUT | `/contas/{id}/` | Atualiza todos os campos | 200, 400, 404 |
| PATCH | `/contas/{id}/` | Atualiza campos parciais | 200, 400, 404 |
| DELETE | `/contas/{id}/` | Remove a conta | 204, 404 |
| POST | `/contas/{id}/depositar/` | Deposita um valor | 200, 400, 404 |
| POST | `/contas/{id}/sacar/` | Saca um valor (não pode passar do saldo) | 200, 400, 404 |
| GET | `/contas/resumo/` | Totais de contas e saldo do banco | 200 |

Filtros da listagem: `?tipo=corrente|poupanca`, `?ativa=true|false`, `?search=` (titular, CPF ou número da conta) e `?ordering=saldo|criada_em|cliente__titular` (use `-` para ordem decrescente).

### Clientes

| Verbo | Rota | Descrição | Status |
|---|---|---|---|
| GET | `/clientes/` | Lista clientes (filtro `?cpf=`) | 200 |
| POST | `/clientes/` | Cria cliente | 201, 400 |
| GET | `/clientes/{id}/` | Detalha um cliente | 200, 404 |
| PUT | `/clientes/{id}/` | Atualiza todos os campos | 200, 400, 404 |
| PATCH | `/clientes/{id}/` | Atualiza campos parciais | 200, 400, 404 |
| DELETE | `/clientes/{id}/` | Remove o cliente (e suas contas) | 204, 404 |

## Exemplos de requisição e resposta

### POST `/api/contas/`
Requisição:
```json
{
  "cliente": { "titular": "Maria Silva", "cpf": "12345678901" },
  "numero_conta": "1234567",
  "saldo": "100.00",
  "tipo": "corrente"
}
```
Resposta `201 Created`:
```json
{
  "id": 1,
  "cliente": { "id": 1, "titular": "Maria Silva", "cpf": "12345678901" },
  "numero_conta": "1234567",
  "saldo": "100.00",
  "tipo": "corrente",
  "ativa": true,
  "criada_em": "2026-12-04T21:18:36.229576Z"
}
```
Erro de validação `400 Bad Request` (CPF curto, número repetido e saldo negativo):
```json
{
  "cliente": { "cpf": ["O CPF deve conter exatamente 11 dígitos numéricos."] },
  "numero_conta": ["Já existe uma conta com este número."],
  "saldo": ["O saldo não pode ser negativo."]
}
```

### GET `/api/contas/`
Resposta `200 OK`:
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "cliente": { "id": 1, "titular": "Maria Silva", "cpf": "12345678901" },
      "numero_conta": "1234567",
      "saldo": "100.00",
      "tipo": "corrente",
      "ativa": true,
      "criada_em": "2026-12-04T21:18:36.229576Z"
    }
  ]
}
```

### GET `/api/contas/1/`
Resposta `200 OK`: o mesmo objeto do POST acima.
Id inexistente (`/api/contas/99/`) retorna `404 Not Found`:
```json
{ "detail": "Conta não encontrada." }
```

### PUT `/api/contas/1/`
Requisição (todos os campos):
```json
{
  "cliente": { "titular": "Maria S. Souza", "cpf": "12345678901" },
  "numero_conta": "1234567",
  "saldo": "100.00",
  "tipo": "poupanca",
  "ativa": true
}
```
Resposta `200 OK`:
```json
{
  "id": 1,
  "cliente": { "id": 1, "titular": "Maria S. Souza", "cpf": "12345678901" },
  "numero_conta": "1234567",
  "saldo": "100.00",
  "tipo": "poupanca",
  "ativa": true,
  "criada_em": "2026-12-04T21:18:36.229576Z"
}
```

### PATCH `/api/contas/1/`
Requisição (só o que muda):
```json
{ "ativa": false }
```
Resposta `200 OK`: a conta completa, agora com `"ativa": false`.

### DELETE `/api/contas/1/`
Sem corpo. Resposta `204 No Content` (sem conteúdo).

### POST `/api/contas/1/depositar/`
Requisição:
```json
{ "valor": 50 }
```
Resposta `200 OK`:
```json
{
  "mensagem": "Depósito realizado com sucesso.",
  "conta": {
    "id": 1,
    "cliente": { "id": 1, "titular": "Maria S. Souza", "cpf": "12345678901" },
    "numero_conta": "1234567",
    "saldo": "150.00",
    "tipo": "poupanca",
    "ativa": true,
    "criada_em": "2026-12-04T21:18:36.229576Z"
  }
}
```

### POST `/api/contas/1/sacar/`
Requisição `{ "valor": 500 }` com saldo de 150,00 → `400 Bad Request`:
```json
{ "detail": "Saldo insuficiente. Saldo atual: R$ 150.00." }
```
Com saldo suficiente, a resposta é `200 OK` no mesmo formato do depósito (`"Saque realizado com sucesso."`).

### GET `/api/contas/resumo/`
Resposta `200 OK`:
```json
{
  "total_contas": 1,
  "contas_ativas": 1,
  "contas_inativas": 0,
  "contas_corrente": 0,
  "contas_poupanca": 1,
  "saldo_total": "150.00"
}
```
Outros verbos nessa rota retornam `405 Method Not Allowed` (ex.: `POST /api/contas/resumo/`):
```json
{ "detail": "Método \"POST\" não é permitido." }
```

### POST `/api/clientes/`
Requisição:
```json
{ "titular": "João Lima", "cpf": "98765432100" }
```
Resposta `201 Created`:
```json
{ "id": 2, "titular": "João Lima", "cpf": "98765432100" }
```

### GET `/api/clientes/` e GET `/api/clientes/2/`
Lista `200 OK` (sem paginação):
```json
[
  { "id": 2, "titular": "João Lima", "cpf": "98765432100" },
  { "id": 1, "titular": "Maria S. Souza", "cpf": "12345678901" }
]
```
Detalhe `200 OK`: `{ "id": 2, "titular": "João Lima", "cpf": "98765432100" }`

### PUT `/api/clientes/2/`
Requisição:
```json
{ "titular": "João P. Lima", "cpf": "98765432100" }
```
Resposta `200 OK`:
```json
{ "id": 2, "titular": "João P. Lima", "cpf": "98765432100" }
```

### PATCH `/api/clientes/2/`
Requisição:
```json
{ "titular": "João Pedro Lima" }
```
Resposta `200 OK`:
```json
{ "id": 2, "titular": "João Pedro Lima", "cpf": "98765432100" }
```

### DELETE `/api/clientes/2/`
Resposta `204 No Content` (sem corpo).

## Testes da API (coleção Postman)

A coleção com todas as requisições está em [`postman/bancodigital.postman_collection.json`](postman/bancodigital.postman_collection.json).
Para usar: no Postman, **Import** → selecione o arquivo → com o servidor rodando, execute as requisições na ordem (Contas, depois Clientes).

Prints dos testes (Postman):

**POST `/api/contas/`** (criar conta)

![Criar conta](telas/criar_conta.png)

**GET `/api/contas/`** (listar contas)

![Listar contas](telas/lista_contas.png)

**POST `/api/clientes/`** (criar cliente)

![Criar cliente](telas/criar_cliente.png)

**GET `/api/clientes/`** (listar clientes)

![Listar clientes](telas/lista_cliente.png)

**DELETE `/api/clientes/{id}/`** (remover cliente)

![Remover cliente](telas/remover_cliente.png)


## Testes automatizados

O arquivo `contas/tests.py` tem 25 testes cobrindo os 6 verbos do CRUD, os erros 400, 404 e 405,
as validações, os filtros, a busca, a ordenação, as ações `depositar` e `sacar` e a rota `resumo`.

```bash
python manage.py test
```

**Conexão feita com DBeaver** 
![Dbeaver](telas/conexao_%20DBeaver.png)


