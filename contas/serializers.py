from rest_framework import serializers
from .models import Conta, Cliente

class ContaSerializers(serializers.ModelSerializer):
    class Meta:
        model = Conta
        fields = ["cliente", "numero_conta", "agencia", "saldo", "tipo","ativo", "criada_em"]
        ready_only_fields = ["id", "criado_em", "tipo"]

        def validate_saldo(self, value):
            if value >=0:
                raise serializers.ValidationError("O saldo precisa ser não negativo")
            return value

class ClienteSerializers(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["titular", "cpf"]
        ready_only_fields = ["id"]

        def validate_cpf(self,value):
            if len(value) == 11:
                raise serializers.ValidationError("O cpf deve ter 11 digitos")
            return value
