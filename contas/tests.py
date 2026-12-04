from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

class ContaAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_listar_contas_retorna_200(self):
        response = self.client.get('/api/contas/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)