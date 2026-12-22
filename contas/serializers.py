from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from .models import Cartao, Cliente, Conta, Transacao

# Mensagens usadas quando o id enviado numa chave estrangeira é inválido (400)
ERROS_CONTA = {
    "does_not_exist": "Conta com id {pk_value} não existe.",
    "incorrect_type": "Informe o id da conta (número inteiro).",
}


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "nome", "cpf", "data_nascimento", "email", "telefone"]
        read_only_fields = ["id"]
        # Troca a mensagem padrão do "unique" por mensagens em português
        extra_kwargs = {
            "cpf": {"validators": [UniqueValidator(
                queryset=Cliente.objects.all(), message="Já existe um cliente com este CPF.")]},
            "email": {"validators": [UniqueValidator(
                queryset=Cliente.objects.all(), message="Já existe um cliente com este e-mail.")]},
        }

    def validate_cpf(self, value):
        if not value.isdigit() or len(value) != 11:
            raise serializers.ValidationError("O CPF deve conter exatamente 11 dígitos numéricos.")
        return value

    def validate_data_nascimento(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("A data de nascimento não pode estar no futuro.")
        return value


class ContaSerializer(serializers.ModelSerializer):
    # Envia só o id do cliente; na resposta também mostra o nome (somente leitura)
    cliente_nome = serializers.CharField(source="cliente.nome", read_only=True)

    class Meta:
        model = Conta
        fields = ["id", "cliente", "cliente_nome", "numero_conta", "saldo", "tipo", "ativa", "criada_em"]
        read_only_fields = ["id", "criada_em"]
        extra_kwargs = {
            # Tira o validador automático de "unique" para usar a nossa mensagem
            "numero_conta": {"validators": []},
            # Cliente inexistente -> 400 com mensagem clara
            "cliente": {"error_messages": {
                "does_not_exist": "Cliente com id {pk_value} não existe.",
                "incorrect_type": "Informe o id do cliente (número inteiro).",
            }},
        }

    def validate_saldo(self, value):
        if value < 0:
            raise serializers.ValidationError("O saldo não pode ser negativo.")
        # O saldo só é aceito na criação (saldo inicial).
        # Depois disso, só muda por depósito ou saque, que ficam no extrato.
        if self.instance is not None and value != self.instance.saldo:
            raise serializers.ValidationError(
                "O saldo não pode ser alterado direto. Use depositar ou sacar."
            )
        return value

    def validate_numero_conta(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("O número da conta deve ter só dígitos.")
        contas = Conta.objects.filter(numero_conta=value)
        # No PUT/PATCH, self.instance é a própria conta: ela não conta como repetida
        if self.instance is not None:
            contas = contas.exclude(pk=self.instance.pk)
        if contas.exists():
            raise serializers.ValidationError("Já existe uma conta com este número.")
        return value


class OperacaoSerializer(serializers.Serializer):
    """Valida o corpo de depositar e sacar: {"valor": 50.00, "descricao": "..."}"""

    valor = serializers.DecimalField(max_digits=12, decimal_places=2)
    descricao = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")

    def validate_valor(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("O valor deve ser maior que 0.")
        return value


class TransacaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transacao
        fields = ["id", "conta", "tipo", "valor", "data_hora", "saldo_apos", "descricao"]
        # saldo_apos é calculado pelo sistema, nunca enviado
        read_only_fields = ["id", "data_hora", "saldo_apos"]
        extra_kwargs = {"conta": {"error_messages": ERROS_CONTA}}

    def validate_valor(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("O valor deve ser maior que 0.")
        return value

    def validate_tipo(self, value):
        if value == "transferencia":
            raise serializers.ValidationError("Por esta rota só é possível registrar deposito ou saque.")
        return value


class CartaoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cartao
        fields = ["id", "conta", "numero", "validade", "tipo", "limite", "bloqueado"]
        read_only_fields = ["id"]
        extra_kwargs = {
            "conta": {"error_messages": ERROS_CONTA},
            "numero": {"validators": [UniqueValidator(
                queryset=Cartao.objects.all(), message="Já existe um cartão com este número.")]},
        }

    def validate_numero(self, value):
        if not value.isdigit() or len(value) != 16:
            raise serializers.ValidationError("O número do cartão deve ter exatamente 16 dígitos.")
        return value

    def validate_validade(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError("A validade não pode estar no passado.")
        return value

    def validate_limite(self, value):
        if value < 0:
            raise serializers.ValidationError("O limite não pode ser negativo.")
        return value
