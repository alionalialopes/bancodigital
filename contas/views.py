from decimal import Decimal

from django.db import transaction
from django.db.models import Count, ProtectedError, Sum
from django.http import Http404
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from .models import Cartao, Cliente, Conta, Transacao
from .serializers import (
    CartaoSerializer,
    ClienteSerializer,
    ContaSerializer,
    OperacaoSerializer,
    TransacaoSerializer,
)


# ---------------------------------------------------------------
# Funções de apoio
# ---------------------------------------------------------------

def ler_id(request, nome):
    """Lê um filtro de id da URL (?cliente=1). Valor que não é número -> 400."""
    valor = request.query_params.get(nome)
    if valor is None:
        return None
    if not valor.isdigit():
        raise ValidationError({nome: f"Informe o id de {nome} (número inteiro)."})
    return int(valor)


def ler_booleano(request, nome):
    """Lê um filtro true/false da URL (?ativa=true). Outro valor -> 400."""
    valor = request.query_params.get(nome)
    if valor is None:
        return None
    valor = valor.lower()
    if valor in ["true", "1"]:
        return True
    if valor in ["false", "0"]:
        return False
    raise ValidationError({nome: "Valor inválido. Use true ou false."})


def movimentar(conta_id, tipo, valor, descricao=""):
    """
    Faz um depósito ou saque e registra a Transacao.
    transaction.atomic: ou salva o saldo E a transação, ou não salva nada.
    select_for_update: trava a linha da conta, evitando dois saques ao mesmo tempo.
    """
    with transaction.atomic():
        conta = Conta.objects.select_for_update().get(pk=conta_id)

        if not conta.ativa:
            raise ValidationError({"detail": "Conta inativa não pode receber operações."})

        if tipo == "saque":
            if valor > conta.saldo:
                raise ValidationError({"detail": f"Saldo insuficiente. Saldo atual: R$ {conta.saldo}."})
            conta.saldo -= valor
        else:
            conta.saldo += valor

        conta.save(update_fields=["saldo"])
        return Transacao.objects.create(
            conta=conta, tipo=tipo, valor=valor, saldo_apos=conta.saldo, descricao=descricao
        )


class BaseViewSet(viewsets.ModelViewSet):
    """
    Comportamento comum a todas as rotas:
    - id inexistente -> 404 com mensagem em português
    - apagar registro em uso (PROTECT) -> 409 em vez de erro 500
    """

    mensagem_404 = "Registro não encontrado."

    def get_object(self):
        try:
            return super().get_object()
        except Http404:
            raise NotFound(self.mensagem_404)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError as erro:
            # erro.protected_objects = registros que impedem a exclusão
            em_uso = sorted({str(obj._meta.verbose_name_plural).lower() for obj in erro.protected_objects})
            return Response(
                {"detail": f"Não é possível apagar: este registro está em uso por {' e '.join(em_uso)}."},
                status=status.HTTP_409_CONFLICT,
            )


# ---------------------------------------------------------------
# CLIENTES
# ---------------------------------------------------------------

class ClienteViewSet(BaseViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    mensagem_404 = "Cliente não encontrado."

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["nome", "cpf", "email"]
    ordering_fields = ["nome", "data_nascimento"]


# ---------------------------------------------------------------
# CONTAS: recurso principal
# ---------------------------------------------------------------

class ContaViewSet(BaseViewSet):
    """
    O ModelViewSet cria sozinho as 6 operações do CRUD:
    list (GET), create (POST), retrieve (GET /id/),
    update (PUT), partial_update (PATCH) e destroy (DELETE).
    """

    queryset = Conta.objects.select_related("cliente")
    serializer_class = ContaSerializer
    mensagem_404 = "Conta não encontrada."

    # Extras: ?search=  e  ?ordering=
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["cliente__nome", "cliente__cpf", "numero_conta"]
    ordering_fields = ["cliente__nome", "saldo", "criada_em"]

    def get_queryset(self):
        queryset = super().get_queryset()

        # Os filtros valem só na listagem. No detalhe e nas ações (depositar, sacar)
        # a busca é só pelo id, mesmo que a URL tenha ?tipo= ou outro filtro.
        if self.action != "list":
            return queryset

        # Filtro pela relação: ?cliente=1
        cliente = ler_id(self.request, "cliente")
        if cliente is not None:
            queryset = queryset.filter(cliente_id=cliente)

        # Filtro ?tipo=corrente  ou  ?tipo=poupanca
        tipo = self.request.query_params.get("tipo")
        if tipo is not None:
            tipos_validos = [opcao[0] for opcao in Conta.TIPO_CHOICES]
            if tipo not in tipos_validos:
                raise ValidationError({"tipo": "Tipo inválido. Use corrente ou poupanca."})
            queryset = queryset.filter(tipo=tipo)

        # Filtro ?ativa=true  ou  ?ativa=false
        ativa = ler_booleano(self.request, "ativa")
        if ativa is not None:
            queryset = queryset.filter(ativa=ativa)

        return queryset

    def _operacao(self, request, tipo, mensagem):
        conta = self.get_object()  # id inexistente -> 404
        serializer = OperacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)  # valor inválido -> 400

        transacao = movimentar(
            conta.pk, tipo, serializer.validated_data["valor"], serializer.validated_data["descricao"]
        )
        conta.refresh_from_db()
        return Response({
            "mensagem": mensagem,
            "conta": ContaSerializer(conta).data,
            "transacao": TransacaoSerializer(transacao).data,
        }, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"])
    def depositar(self, request, pk=None):
        return self._operacao(request, "deposito", "Depósito realizado com sucesso.")

    @action(detail=True, methods=["post"])
    def sacar(self, request, pk=None):
        # Saque maior que o saldo -> 400 (verificado em movimentar)
        return self._operacao(request, "saque", "Saque realizado com sucesso.")


# ---------------------------------------------------------------
# TRANSAÇÕES: o extrato
# ---------------------------------------------------------------

class TransacaoViewSet(BaseViewSet):
    """
    Transação é histórico: pode listar, detalhar e criar, mas não alterar nem apagar.
    PUT, PATCH e DELETE devolvem 405.
    """

    queryset = Transacao.objects.select_related("conta")
    serializer_class = TransacaoSerializer
    mensagem_404 = "Transação não encontrada."
    http_method_names = ["get", "post", "head", "options"]

    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["data_hora", "valor"]

    def get_queryset(self):
        queryset = super().get_queryset()

        # Os filtros valem só na listagem. No detalhe e nas ações (depositar, sacar)
        # a busca é só pelo id, mesmo que a URL tenha ?tipo= ou outro filtro.
        if self.action != "list":
            return queryset

        # Extrato de uma conta: ?conta=1
        conta = ler_id(self.request, "conta")
        if conta is not None:
            queryset = queryset.filter(conta_id=conta)

        tipo = self.request.query_params.get("tipo")
        if tipo is not None:
            queryset = queryset.filter(tipo=tipo)

        return queryset

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dados = serializer.validated_data

        # Usa a mesma regra de depositar/sacar: atualiza o saldo e grava a transação
        transacao = movimentar(dados["conta"].pk, dados["tipo"], dados["valor"], dados.get("descricao", ""))
        return Response(self.get_serializer(transacao).data, status=status.HTTP_201_CREATED)


# ---------------------------------------------------------------
# CARTÕES
# ---------------------------------------------------------------

class CartaoViewSet(BaseViewSet):
    queryset = Cartao.objects.select_related("conta")
    serializer_class = CartaoSerializer
    mensagem_404 = "Cartão não encontrado."

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["numero", "conta__numero_conta"]
    ordering_fields = ["validade", "limite"]

    def get_queryset(self):
        queryset = super().get_queryset()

        # Os filtros valem só na listagem. No detalhe e nas ações (depositar, sacar)
        # a busca é só pelo id, mesmo que a URL tenha ?tipo= ou outro filtro.
        if self.action != "list":
            return queryset

        conta = ler_id(self.request, "conta")
        if conta is not None:
            queryset = queryset.filter(conta_id=conta)

        bloqueado = ler_booleano(self.request, "bloqueado")
        if bloqueado is not None:
            queryset = queryset.filter(bloqueado=bloqueado)

        return queryset


# ---------------------------------------------------------------
# RESUMO: rota auxiliar escrita com @api_view
# ---------------------------------------------------------------

def dinheiro(valor):
    """
    Sum devolve None quando não há linhas; quantize deixa com 2 casas decimais.
    Devolve texto ("150.00"), igual aos outros campos de dinheiro da API.
    """
    return str(Decimal(valor or 0).quantize(Decimal("0.01")))


@api_view(["GET"])
def resumo_contas(request):
    """GET /api/contas/resumo/  (outros verbos devolvem 405 automaticamente)"""
    totais = Conta.objects.aggregate(total_contas=Count("id"), saldo_total=Sum("saldo"))

    # annotate + values = GROUP BY: quantidade e saldo de cada tipo de conta
    por_tipo = (
        Conta.objects.values("tipo")
        .annotate(quantidade=Count("id"), saldo_total=Sum("saldo"))
        .order_by("tipo")
    )

    return Response({
        "total_clientes": Cliente.objects.count(),
        "total_contas": totais["total_contas"],
        "contas_ativas": Conta.objects.filter(ativa=True).count(),
        "contas_inativas": Conta.objects.filter(ativa=False).count(),
        "saldo_total": dinheiro(totais["saldo_total"]),
        "por_tipo": [
            {"tipo": item["tipo"], "quantidade": item["quantidade"], "saldo_total": dinheiro(item["saldo_total"])}
            for item in por_tipo
        ],
        "total_transacoes": Transacao.objects.count(),
        "total_cartoes": Cartao.objects.count(),
    })
