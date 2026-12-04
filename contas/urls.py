from django.urls import path

from . import views
urlpatterns = [
   path("contas", views.contas_lista),
   path("contas/<int:pk>", views.contas_detalhe),
   path("clientes", views.cliente_lista),
   path("clientes/<int:pk>", views.cliente_detalhe),
]

