from decimal import Decimal
from django.db.models import Count, Sum

from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from .models import Cliente, Conta
from .serializers import ClienteSerializers, ContaSerializers, OperacaoSerializer


# ---------------------------------------------------------------
# CONTAS: rota principal com ModelViewSet + DefaultRouter
# ---------------------------------------------------------------

class ContaViewSet(viewsets.ModelViewSet):
    """
    O ModelViewSet cria sozinho as 6 operações do CRUD:
    list (GET), create (POST), retrieve (GET /id/),
    update (PUT), partial_update (PATCH) e destroy (DELETE).
    """

    queryset = Conta.objects.all()
    serializer_class = ContaSerializers

    # Extras: ?search=  e  ?ordering=
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["cliente__titular", "cliente__cpf", "numero_conta"]
    ordering_fields = ["cliente__titular", "saldo", "criada_em"]

    def get_queryset(self):
        queryset = Conta.objects.all()

        # Filtro ?tipo=corrente  ou  ?tipo=poupanca
        tipo = self.request.query_params.get("tipo")
        if tipo is not None:
            tipos_validos = [opcao[0] for opcao in Conta.TIPO_CHOICES]
            if tipo not in tipos_validos:
                raise ValidationError({"tipo": "Tipo inválido. Use corrente ou poupanca."})
            queryset = queryset.filter(tipo=tipo)

        # Filtro ?ativa=true  ou  ?ativa=false
        ativa = self.request.query_params.get("ativa")
        if ativa is not None:
            ativa = ativa.lower()
            if ativa in ["true", "1"]:
                queryset = queryset.filter(ativa=True)
            elif ativa in ["false", "0"]:
                queryset = queryset.filter(ativa=False)
            else:
                raise ValidationError({"ativa": "Valor inválido. Use true ou false."})

        return queryset

    def get_object(self):
        # Se o id não existir, devolve 404 com mensagem em português
        try:
            return super().get_object()
        except Http404:
            raise NotFound("Conta não encontrada.")

    def validar_operacao(self, request, conta):
        """Valida o valor enviado e se a conta está ativa. Devolve o valor."""
        serializer = OperacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True) # valor inválido -> 400
        if not conta.ativa:
            raise ValidationError({"detail": "Conta inativa não pode receber operações."})
        return serializer.validated_data["valor"]

    @action(detail=True, methods=["post"])
    def depositar(self, request, pk=None):
        conta = self.get_object()  # id inexistente -> 404
        valor = self.validar_operacao(request, conta)

        conta.saldo += valor
        conta.save(update_fields=["saldo"])
        
        return Response({"mensagem": "Depósito realizado com sucesso.", "conta": ContaSerializers(conta).data}, status=status.HTTP_200_OK,)

    @action(detail=True, methods=["post"])
    def sacar(self, request, pk=None):
        conta = self.get_object()
        valor = self.validar_operacao(request, conta)

        # Regra de negócio: saque maior que o saldo -> 400
        if valor > conta.saldo:
            return Response({"detail": f"Saldo insuficiente. Saldo atual: R$ {conta.saldo}."}, status=status.HTTP_400_BAD_REQUEST,)

        conta.saldo -= valor
        conta.save(update_fields=["saldo"])
        
        return Response({"mensagem": "Saque realizado com sucesso.", "conta": ContaSerializers(conta).data}, status=status.HTTP_200_OK,)

# ---------------------------------------------------------------
# CONTAS: rota auxiliar escrita com @api_view
# ---------------------------------------------------------------

@api_view(["GET"])
def resumo_contas(request):
    """GET /api/contas/resumo/  (outros verbos devolvem 405 automaticamente)"""
    totais = Conta.objects.aggregate(total_contas=Count("id"), saldo_total=Sum("saldo"))
    # Sum devolve None quando não há contas; quantize deixa com 2 casas decimais
    saldo_total = Decimal(totais["saldo_total"] or 0).quantize(Decimal("0.01"))

    return Response({
        "total_contas": totais["total_contas"],
        "contas_ativas": Conta.objects.filter(ativa=True).count(),
        "contas_inativas": Conta.objects.filter(ativa=False).count(),
        "contas_corrente": Conta.objects.filter(tipo="corrente").count(),
        "contas_poupanca": Conta.objects.filter(tipo="poupanca").count(),
        "saldo_total": saldo_total,
    })

# ---------------------------------------------------------------
# CLIENTES (feito pela Alionália, com @api_view)
# ---------------------------------------------------------------

@api_view(["GET", "POST"])
def cliente_lista(request):
    #GET
    if request.method == "GET":
        cliente = Cliente.objects.all()
        cpf = request.query_params.get("cpf")
        if cpf:
            cliente = cliente.filter(cpf__icontains=cpf)
        return Response(ClienteSerializers(cliente, many=True).data)

    #POST
    serializer = ClienteSerializers(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["PUT", "PATCH", "DELETE", "GET"])
def cliente_detalhe(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk)
    serializer_get = ClienteSerializers(cliente)

    if request.method == "GET":
        return Response(serializer_get.data, status=status.HTTP_200_OK)

    if request.method == "DELETE":
        cliente.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # PUT atualiza todos os campos; PATCH atualiza só os enviados
    serializer = ClienteSerializers(
        cliente,
        data=request.data,
        partial=request.method == "PATCH",
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data)