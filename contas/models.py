from django.db import models
from django.db.models import Q


class Cliente(models.Model):
    """Titular das contas. Na Entrega 2 passa a ter cadastro completo."""

    nome = models.CharField(max_length=120)
    cpf = models.CharField(max_length=11, unique=True)
    data_nascimento = models.DateField()
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.nome} ({self.cpf})"

    class Meta:
        ordering = ["nome"]
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"


class Conta(models.Model):
    """Conta bancária: recurso principal da API (/api/contas/)"""

    TIPO_CHOICES = [
        ("corrente", "Conta Corrente"),
        ("poupanca", "Conta Poupança"),
    ]

    # PROTECT: um cliente com contas não pode ser apagado (o histórico não pode sumir)
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="contas")
    numero_conta = models.CharField(max_length=7, unique=True)
    saldo = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tipo = models.CharField(max_length=8, choices=TIPO_CHOICES)
    ativa = models.BooleanField(default=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.cliente.nome} ({self.numero_conta})"

    class Meta:
        ordering = ["-criada_em"]
        verbose_name = "Conta"
        verbose_name_plural = "Contas"
        constraints = [
            # Regra também no banco: o saldo nunca fica negativo
            models.CheckConstraint(condition=Q(saldo__gte=0), name="conta_saldo_nao_negativo"),
        ]


class Transacao(models.Model):
    """Cada depósito ou saque de uma conta (o extrato)."""

    TIPO_CHOICES = [
        ("deposito", "Depósito"),
        ("saque", "Saque"),
        ("transferencia", "Transferência"),
    ]

    # PROTECT: uma conta com movimentações não pode ser apagada (o extrato não pode sumir)
    conta = models.ForeignKey(Conta, on_delete=models.PROTECT, related_name="transacoes")
    tipo = models.CharField(max_length=13, choices=TIPO_CHOICES)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    data_hora = models.DateTimeField(auto_now_add=True)
    saldo_apos = models.DecimalField(max_digits=12, decimal_places=2)
    descricao = models.CharField(max_length=150, blank=True)

    def __str__(self):
        return f"{self.get_tipo_display()} de R$ {self.valor} - conta {self.conta.numero_conta}"

    class Meta:
        ordering = ["-data_hora", "-id"]
        verbose_name = "Transação"
        verbose_name_plural = "Transações"
        constraints = [
            models.CheckConstraint(condition=Q(valor__gt=0), name="transacao_valor_positivo"),
        ]
        indexes = [
            # O extrato busca as transações de uma conta ordenadas por data
            models.Index(fields=["conta", "data_hora"], name="transacao_extrato_idx"),
        ]


class Cartao(models.Model):
    """Cartão vinculado a uma conta. Só números fictícios; o CVV não é guardado."""

    TIPO_CHOICES = [
        ("debito", "Débito"),
        ("credito", "Crédito"),
    ]

    # PROTECT: uma conta com cartões não pode ser apagada sem antes tratar os cartões
    conta = models.ForeignKey(Conta, on_delete=models.PROTECT, related_name="cartoes")
    numero = models.CharField(max_length=16, unique=True)
    validade = models.DateField()
    tipo = models.CharField(max_length=7, choices=TIPO_CHOICES)
    limite = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bloqueado = models.BooleanField(default=False)

    def __str__(self):
        return f"Cartão {self.get_tipo_display()} final {self.numero[-4:]}"

    class Meta:
        ordering = ["numero"]
        verbose_name = "Cartão"
        verbose_name_plural = "Cartões"
        constraints = [
            models.CheckConstraint(condition=Q(limite__gte=0), name="cartao_limite_nao_negativo"),
        ]
