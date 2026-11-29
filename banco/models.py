from datetime import date
from os import name
from sys import maxsize
from django.db import models

class Usuario(models.Model):
    """Dados do usuario do banco"""
    nome = models.CharField(max_length=200)
    data_nascimento = models.DateTimeField()
    endereco = models.CharField()
    email = models.EmailField()
    cpf = models.CharField(max_length=11)
    telefone = models.CharField(max_length=11)

    def __str__(self):
        """Devolver uma representaçao do string do modelo"""
        return f"{self.nome}, {self.data_nascimento}, {self.endereco}, {self.email}, {self.cpf}, {self.telefone}"
