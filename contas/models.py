from datetime import date
from os import name
from sys import maxsize
from django.db import models

class Cliente(models.Model):
    """Dados do cliente do banco"""
    titular = models.CharField(max_length=200)
    cpf = models.CharField(max_length=11)

   
    def __str__(self):
        """Devolver uma representaçao do string do modelo"""
        return f"{self.titular},, {self.cpf}"
    class Meta:
        ordering = ["titular"]

class Conta(models.Model):
    """Dados da conta do cliente"""
    TIPO_CONTA = {
        'CC': 'Conta Corrente',
        'CP': 'Conta Poupança',
    }
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE)
    numero_conta = models.CharField(max_length=7, unique=True)
    agencia = models.CharField(max_length=4)
    saldo = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tipo = models.CharField(max_length=10, choices=TIPO_CONTA)
    ativo = models.BooleanField(default=True) # type: ignore
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Devolver uma representaçao do string do modelo"""
        return f"{self.cliente}, {self.numero_conta}, {self.agencia}, {self.saldo}, {self.tipo}, {self.ativo}, {self.criada_em}"

    class Meta:
        ordering = ["id"]
    
