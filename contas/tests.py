from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import Cartao, Cliente, Conta, Transacao


def criar_cliente(**alteracoes):
    dados = {
        "nome": "Maria Silva",
        "cpf": "12345678901",
        "data_nascimento": date(1990, 5, 10),
        "email": "maria@exemplo.com",
        "telefone": "11912345678",
    }
    dados.update(alteracoes)
    return Cliente.objects.create(**dados)


class ContaAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_listar_contas_retorna_200(self):
        response = self.client.get("/api/contas/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_detalhar_conta_inexistente_retorna_404(self):
        response = self.client.get("/api/contas/9999/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_criar_conta_dados_invalidos_retorna_400(self):
        response = self.client.post("/api/contas/", {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ContaCrudTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.cliente = criar_cliente()
        self.outro_cliente = criar_cliente(
            nome="João Souza", cpf="98765432100", email="joao@exemplo.com"
        )
        self.conta = Conta.objects.create(
            cliente=self.cliente, numero_conta="0001", saldo=Decimal("100.00"), tipo="corrente"
        )
        self.url_lista = "/api/contas/"
        self.url_detalhe = f"/api/contas/{self.conta.id}/"

    def dados_validos(self, **alteracoes):
        dados = {
            "cliente": self.outro_cliente.id,
            "numero_conta": "0002",
            "saldo": "50.00",
            "tipo": "poupanca",
            "ativa": True,
        }
        dados.update(alteracoes)
        return dados

    # ---------- CRUD ----------

    def test_criar_retorna_201(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Conta.objects.count(), 2)
        self.assertEqual(resposta.data["cliente"], self.outro_cliente.id)
        self.assertEqual(resposta.data["cliente_nome"], "João Souza")

    def test_detalhar_retorna_200(self):
        resposta = self.client.get(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["numero_conta"], "0001")

    def test_put_substitui_e_retorna_200(self):
        # O PUT manda o saldo atual: o saldo só muda por depositar e sacar
        dados = self.dados_validos(numero_conta="0001", saldo="100.00")
        resposta = self.client.put(self.url_detalhe, dados, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["cliente"], self.outro_cliente.id)
        self.assertEqual(resposta.data["tipo"], "poupanca")

    def test_put_incompleto_retorna_400(self):
        # PUT exige todos os campos obrigatórios
        resposta = self.client.put(self.url_detalhe, {"numero_conta": "0001"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_altera_so_o_campo_enviado(self):
        resposta = self.client.patch(self.url_detalhe, {"ativa": False}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertFalse(resposta.data["ativa"])
        self.assertEqual(resposta.data["cliente_nome"], "Maria Silva")

    def test_delete_retorna_204(self):
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Conta.objects.exists())

    def test_verbo_nao_permitido_retorna_405(self):
        resposta = self.client.delete(self.url_lista)
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # ---------- Validações ----------

    def test_cliente_inexistente_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(cliente=9999), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data["cliente"][0], "Cliente com id 9999 não existe.")

    def test_saldo_negativo_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(saldo="-10.00"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("saldo", resposta.data)

    def test_numero_conta_repetido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(numero_conta="0001"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero_conta", resposta.data)

    def test_numero_conta_com_letras_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(numero_conta="12A4"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero_conta", resposta.data)

    def test_patch_no_saldo_retorna_400(self):
        resposta = self.client.patch(self.url_detalhe, {"saldo": "999999.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("saldo", resposta.data)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("100.00"))

    # ---------- Filtros, busca e ordenação ----------

    def test_filtro_por_cliente(self):
        self.client.post(self.url_lista, self.dados_validos(), format="json")
        resposta = self.client.get(self.url_lista, {"cliente": self.cliente.id})
        self.assertEqual(resposta.data["count"], 1)
        self.assertEqual(resposta.data["results"][0]["numero_conta"], "0001")

    def test_filtro_cliente_invalido_retorna_400(self):
        resposta = self.client.get(self.url_lista, {"cliente": "abc"})
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filtro_por_tipo(self):
        self.client.post(self.url_lista, self.dados_validos(), format="json")
        resposta = self.client.get(self.url_lista, {"tipo": "poupanca"})
        self.assertEqual(resposta.data["count"], 1)
        self.assertEqual(resposta.data["results"][0]["tipo"], "poupanca")

    def test_filtro_por_ativa(self):
        self.client.post(self.url_lista, self.dados_validos(ativa=False), format="json")
        resposta = self.client.get(self.url_lista, {"ativa": "false"})
        self.assertEqual(resposta.data["count"], 1)
        self.assertFalse(resposta.data["results"][0]["ativa"])

    def test_filtro_invalido_retorna_400(self):
        resposta = self.client.get(self.url_lista, {"tipo": "investimento"})
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_busca_por_nome_do_cliente(self):
        resposta = self.client.get(self.url_lista, {"search": "maria"})
        self.assertEqual(resposta.data["count"], 1)

    def test_ordenacao_por_nome_do_cliente(self):
        resposta = self.client.get(self.url_lista, {"ordering": "cliente__nome"})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    # ---------- Ações depositar e sacar ----------

    def test_depositar_cria_transacao(self):
        resposta = self.client.post(f"{self.url_detalhe}depositar/", {"valor": "50.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("150.00"))
        transacao = Transacao.objects.get()
        self.assertEqual(transacao.tipo, "deposito")
        self.assertEqual(transacao.saldo_apos, Decimal("150.00"))

    def test_depositar_valor_zero_retorna_400(self):
        resposta = self.client.post(f"{self.url_detalhe}depositar/", {"valor": "0"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sacar_cria_transacao(self):
        resposta = self.client.post(f"{self.url_detalhe}sacar/", {"valor": "30.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("70.00"))
        self.assertEqual(resposta.data["transacao"]["tipo"], "saque")
        self.assertEqual(resposta.data["transacao"]["saldo_apos"], "70.00")

    def test_sacar_mais_que_saldo_retorna_400(self):
        resposta = self.client.post(f"{self.url_detalhe}sacar/", {"valor": "500.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("100.00"))
        self.assertFalse(Transacao.objects.exists())

    def test_operacao_em_conta_inativa_retorna_400(self):
        self.conta.ativa = False
        self.conta.save()
        resposta = self.client.post(f"{self.url_detalhe}depositar/", {"valor": "10.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_filtro_na_url_nao_atrapalha_a_acao(self):
        # Os filtros valem só na listagem: ?tipo=poupanca não esconde a conta corrente
        resposta = self.client.post(
            f"{self.url_detalhe}depositar/?tipo=poupanca", {"valor": "10.00"}, format="json"
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    def test_sacar_conta_inexistente_retorna_404(self):
        resposta = self.client.post("/api/contas/9999/sacar/", {"valor": "10.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    # ---------- Integridade (PROTECT -> 409) ----------

    def test_apagar_conta_com_transacao_retorna_409(self):
        self.client.post(f"{self.url_detalhe}depositar/", {"valor": "10.00"}, format="json")
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Conta.objects.filter(pk=self.conta.pk).exists())

    def test_apagar_conta_com_cartao_retorna_409(self):
        Cartao.objects.create(
            conta=self.conta, numero="4000000000000001",
            validade=date.today() + timedelta(days=365), tipo="debito",
        )
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)

    # ---------- Rota auxiliar resumo ----------

    def test_resumo(self):
        resposta = self.client.get("/api/contas/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["total_contas"], 1)
        self.assertEqual(resposta.data["saldo_total"], "100.00")
        self.assertEqual(resposta.data["por_tipo"][0]["tipo"], "corrente")
        self.assertEqual(resposta.data["por_tipo"][0]["quantidade"], 1)

    def test_resumo_post_retorna_405(self):
        resposta = self.client.post("/api/contas/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class ClienteTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.cliente = criar_cliente()
        self.url_lista = "/api/clientes/"
        self.url_detalhe = f"/api/clientes/{self.cliente.id}/"

    def dados_validos(self, **alteracoes):
        dados = {
            "nome": "Ana Costa",
            "cpf": "11122233344",
            "data_nascimento": "1985-03-20",
            "email": "ana@exemplo.com",
            "telefone": "11988887777",
        }
        dados.update(alteracoes)
        return dados

    def test_criar_cliente_retorna_201(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Cliente.objects.count(), 2)

    def test_cpf_invalido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(cpf="123"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cpf", resposta.data)

    def test_cpf_repetido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(cpf="12345678901"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(resposta.data["cpf"][0], "Já existe um cliente com este CPF.")

    def test_email_repetido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(email="maria@exemplo.com"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", resposta.data)

    def test_patch_cliente_retorna_200(self):
        resposta = self.client.patch(self.url_detalhe, {"telefone": "11900000000"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["telefone"], "11900000000")

    def test_apagar_cliente_sem_conta_retorna_204(self):
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)

    def test_apagar_cliente_com_conta_retorna_409(self):
        Conta.objects.create(cliente=self.cliente, numero_conta="0001", tipo="corrente")
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_409_CONFLICT)
        self.assertIn("contas", resposta.data["detail"])
        self.assertTrue(Cliente.objects.filter(pk=self.cliente.pk).exists())

    def test_cliente_inexistente_retorna_404(self):
        resposta = self.client.get("/api/clientes/9999/")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)


class TransacaoTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.conta = Conta.objects.create(
            cliente=criar_cliente(), numero_conta="0001", saldo=Decimal("100.00"), tipo="corrente"
        )
        self.url_lista = "/api/transacoes/"

    def test_criar_saque_atualiza_saldo(self):
        dados = {"conta": self.conta.id, "tipo": "saque", "valor": "40.00", "descricao": "Mercado"}
        resposta = self.client.post(self.url_lista, dados, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resposta.data["saldo_apos"], "60.00")
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("60.00"))

    def test_conta_inexistente_retorna_400(self):
        dados = {"conta": 9999, "tipo": "deposito", "valor": "10.00"}
        resposta = self.client.post(self.url_lista, dados, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("conta", resposta.data)

    def test_filtro_por_conta(self):
        self.client.post(f"/api/contas/{self.conta.id}/depositar/", {"valor": "10.00"}, format="json")
        resposta = self.client.get(self.url_lista, {"conta": self.conta.id})
        self.assertEqual(resposta.data["count"], 1)

    def test_alterar_transacao_retorna_405(self):
        self.client.post(f"/api/contas/{self.conta.id}/depositar/", {"valor": "10.00"}, format="json")
        transacao = Transacao.objects.get()
        resposta = self.client.delete(f"{self.url_lista}{transacao.id}/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)


class CartaoTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.conta = Conta.objects.create(cliente=criar_cliente(), numero_conta="0001", tipo="corrente")
        self.url_lista = "/api/cartoes/"

    def dados_validos(self, **alteracoes):
        dados = {
            "conta": self.conta.id,
            "numero": "4000000000000001",
            "validade": str(date.today() + timedelta(days=365)),
            "tipo": "credito",
            "limite": "1500.00",
            "bloqueado": False,
        }
        dados.update(alteracoes)
        return dados

    def test_criar_cartao_retorna_201(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.conta.cartoes.count(), 1)

    def test_numero_invalido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(numero="1234"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero", resposta.data)

    def test_numero_repetido_retorna_400(self):
        self.client.post(self.url_lista, self.dados_validos(), format="json")
        resposta = self.client.post(self.url_lista, self.dados_validos(), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero", resposta.data)

    def test_bloquear_cartao_com_patch(self):
        criado = self.client.post(self.url_lista, self.dados_validos(), format="json")
        resposta = self.client.patch(f"{self.url_lista}{criado.data['id']}/", {"bloqueado": True}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertTrue(resposta.data["bloqueado"])

    def test_apagar_cartao_retorna_204(self):
        criado = self.client.post(self.url_lista, self.dados_validos(), format="json")
        resposta = self.client.delete(f"{self.url_lista}{criado.data['id']}/")
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
