from enum import unique
from django.db import models
from django.forms import EmailField


class Cliente(models.Model):
    """Dados do cliente do banco"""
    titular = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    email = models.EmailField(max_length=254, unique=True)
    telefone = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.titular} ({self.cpf}) {self.email}"

    class Meta:
        ordering = ["titular"]


class Conta(models.Model):
    """Conta bancária: recurso principal da API (/api/contas/)"""

    TIPO_CHOICES = [
        ('corrente', 'Conta Corrente'),
        ('poupanca', 'Conta Poupança'),
    ]

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    numero_conta = models.CharField(max_length=7, unique=True)
    saldo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tipo = models.CharField(max_length=8, choices=TIPO_CHOICES)
    ativa = models.BooleanField(default=True)
    criada_em = models.DateTimeField(auto_now_add=True) 

    def __str__(self):
        return f"{self.cliente.titular} ({self.numero_conta})"

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "Conta"
        verbose_name_plural = "Contas"