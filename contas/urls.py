from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("clientes", views.ClienteViewSet, basename="cliente")
router.register("contas", views.ContaViewSet, basename="conta")
router.register("transacoes", views.TransacaoViewSet, basename="transacao")
router.register("cartoes", views.CartaoViewSet, basename="cartao")

urlpatterns = [
    # Vem antes do router, senão "resumo" seria lido como o id de uma conta
    path("contas/resumo/", views.resumo_contas, name="contas-resumo"),
    path("", include(router.urls)),
]
