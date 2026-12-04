from django.urls import path

from . import views
urlpatterns = [
   path("contas",views.contas_lista), 
   path("clientes",views.cliente_lista),
]

