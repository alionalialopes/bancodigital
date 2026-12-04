from decimal import Decimal

from rest_framework import serializers

from .models import Cliente, Conta


class ContaSerializers(serializers.ModelSerializer):
    class Meta:
        model = Conta
        fields = ["id", "titular", "cpf", "numero_conta", "saldo", "tipo", "ativa", "criada_em"]
        read_only_fields = ["id", "criada_em"]
        # Tira o validador automático de "unique" do model para usar a nossa mensagem
        extra_kwargs = {"numero_conta": {"validators": []}}

    def validate_cpf(self, value):
        if not value.isdigit() or len(value) != 11:
            raise serializers.ValidationError("O CPF deve conter exatamente 11 dígitos numéricos.")
        return value

    def validate_saldo(self, value):
        if value < 0:
            raise serializers.ValidationError("O saldo não pode ser negativo.")
        return value

    def validate_numero_conta(self, value):
        contas = Conta.objects.filter(numero_conta=value)
        # No PUT/PATCH, self.instance é a própria conta: ela não conta como repetida
        if self.instance is not None:
            contas = contas.exclude(pk=self.instance.pk)
        if contas.exists():
            raise serializers.ValidationError("Já existe uma conta com este número.")
        return value


class OperacaoSerializer(serializers.Serializer):
    """Valida o corpo de depositar e sacar: {"valor": 50.00}"""

    valor = serializers.DecimalField(max_digits=10, decimal_places=2)

    def validate_valor(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("O valor deve ser maior que 0.")
        return value


class ClienteSerializers(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "titular", "cpf"]
        read_only_fields = ["id"]

    def validate_cpf(self, value):
        if not value.isdigit() or len(value) != 11:
            raise serializers.ValidationError("O CPF deve conter exatamente 11 dígitos numéricos.")
        return value