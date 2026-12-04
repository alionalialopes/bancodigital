from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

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