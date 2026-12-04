from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("contas", views.ContaViewSet, basename="conta")

urlpatterns = [
    path("contas/resumo/", views.resumo_contas, name="contas-resumo"),
    path("clientes/", views.cliente_lista),
    path("clientes/<int:pk>/", views.cliente_detalhe),
    path("", include(router.urls)),
]