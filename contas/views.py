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



