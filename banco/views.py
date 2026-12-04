from django.http import HttpResponse
from django.http import JsonResponse

# Create your views here.
def index(request):
    return HttpResponse(b'Hello, World!')

def depositar(request):
    return JsonResponse ({"mensagem": "Eu te amo" })

def cliente(request):
    return JsonResponse ({"mensagem": "Eu te amo" })