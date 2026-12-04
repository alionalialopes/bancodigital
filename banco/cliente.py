from django.http import JsonResponse

def cliente(request):
    return JsonResponse ({"mensagem": "Eu te amo" })

    