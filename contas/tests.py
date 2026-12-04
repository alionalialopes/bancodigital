from decimal import Decimal

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from .models import Cliente, Conta

class ContaAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_listar_contas_retorna_200(self):
        response = self.client.get('/api/contas/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    def test_detalhar_conta_inexistente_retorna_404(self):
        response = self.client.get('/api/contas/9999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    def test_criar_conta_dados_invalidos_retorna_400(self):
        response = self.client.post('/api/contas/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ContaCrudTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        cliente = Cliente.objects.create(titular="Maria Silva", cpf="12345678901")
        self.conta = Conta.objects.create(
            cliente=cliente, numero_conta="0001", saldo=Decimal("100.00"), tipo="corrente"
        )
        self.url_lista = "/api/contas/"
        self.url_detalhe = f"/api/contas/{self.conta.id}/"

    def dados_validos(self, **alteracoes):
        dados = {
            "cliente": {"titular": "João Souza", "cpf": "98765432100"},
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
        self.assertEqual(resposta.data["cliente"]["titular"], "João Souza")

    def test_detalhar_retorna_200(self):
        resposta = self.client.get(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["numero_conta"], "0001")

    def test_put_substitui_e_retorna_200(self):
        dados = self.dados_validos(numero_conta="0001")
        dados["cliente"] = {"titular": "Maria S. Oliveira", "cpf": "12345678901"}
        resposta = self.client.put(self.url_detalhe, dados, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["cliente"]["titular"], "Maria S. Oliveira")
        self.assertEqual(resposta.data["tipo"], "poupanca")

    def test_put_incompleto_retorna_400(self):
        # PUT exige todos os campos obrigatórios
        resposta = self.client.put(self.url_detalhe, {"numero_conta": "0001"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_altera_so_o_campo_enviado(self):
        resposta = self.client.patch(self.url_detalhe, {"ativa": False}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertFalse(resposta.data["ativa"])
        self.assertEqual(resposta.data["cliente"]["titular"], "Maria Silva")

    def test_delete_retorna_204(self):
        resposta = self.client.delete(self.url_detalhe)
        self.assertEqual(resposta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Conta.objects.exists())

    def test_verbo_nao_permitido_retorna_405(self):
        resposta = self.client.delete(self.url_lista)
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    # ---------- Validações ----------

    def test_cpf_invalido_retorna_400(self):
        dados = self.dados_validos(cliente={"titular": "X", "cpf": "123"})
        resposta = self.client.post(self.url_lista, dados, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cpf", resposta.data["cliente"])

    def test_saldo_negativo_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(saldo="-10.00"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("saldo", resposta.data)

    def test_numero_conta_repetido_retorna_400(self):
        resposta = self.client.post(self.url_lista, self.dados_validos(numero_conta="0001"), format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("numero_conta", resposta.data)

    # ---------- Filtros, busca e ordenação ----------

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

    def test_busca_por_titular(self):
        resposta = self.client.get(self.url_lista, {"search": "maria"})
        self.assertEqual(resposta.data["count"], 1)

    def test_ordenacao_por_titular(self):
        resposta = self.client.get(self.url_lista, {"ordering": "cliente__titular"})
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)

    # ---------- Ações depositar e sacar ----------

    def test_depositar(self):
        resposta = self.client.post(f"{self.url_detalhe}depositar/", {"valor": "50.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("150.00"))

    def test_depositar_valor_zero_retorna_400(self):
        resposta = self.client.post(f"{self.url_detalhe}depositar/", {"valor": "0"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)

    def test_sacar(self):
        resposta = self.client.post(f"{self.url_detalhe}sacar/", {"valor": "30.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("70.00"))

    def test_sacar_mais_que_saldo_retorna_400(self):
        resposta = self.client.post(f"{self.url_detalhe}sacar/", {"valor": "500.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_400_BAD_REQUEST)
        self.conta.refresh_from_db()
        self.assertEqual(self.conta.saldo, Decimal("100.00"))

    def test_sacar_conta_inexistente_retorna_404(self):
        resposta = self.client.post("/api/contas/9999/sacar/", {"valor": "10.00"}, format="json")
        self.assertEqual(resposta.status_code, status.HTTP_404_NOT_FOUND)

    # ---------- Rota auxiliar resumo ----------

    def test_resumo(self):
        resposta = self.client.get("/api/contas/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertEqual(resposta.data["total_contas"], 1)

    def test_resumo_post_retorna_405(self):
        resposta = self.client.post("/api/contas/resumo/")
        self.assertEqual(resposta.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)