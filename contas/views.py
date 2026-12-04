from django.core.serializers import serialize
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response, Serializer
 
from .models import Conta, Cliente
from .serializers import ContaSerializers, ClienteSerializers

@api_view (["GET", "POST"])
def contas_lista(request):
    #GET
    if request.method == "GET":
        contas = Conta.objects.all()
        numero_conta = request.query_params.get("numeroconta")
        if numero_conta:
            contas = contas.filter(numero_conta__icontains=numero_conta)
        return Response(ContaSerializers(contas,many=True).data)

    #POST
    serializer = ContaSerializers(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_201_CREATED)

@api_view (["PUT", "PATCH", "DELETE"])
def contas_detalhe(request):
    #PUT
    if request.method == "PUT":
        contas = get_object_or_404(Conta)
        serializer = ContaSerializers(contas, data=request.data)
        if serializer.is_valid():
            serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)    

    # PUT atualiza todos os campos; PATCH atualiza só os enviados
   

@api_view (["GET", "POST"])
def cliente_lista(request):
    #GET
    if request.method == "GET":
        cliente = Cliente.objects.all()
        cpf = request.query_params.get("cpf")
        if cpf:
            cliente = cliente.filter(cpf__icontains=cpf)
        return Response(ClienteSerializers(cliente,many=True).data)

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
        return Response (serializer_get.data, status=status.HTTP_200_OK)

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

