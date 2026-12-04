from django.contrib import admin

from .models import Cliente, Conta


@admin.register(Conta)
class ContaAdmin(admin.ModelAdmin):
    list_display = ('id', 'titular', 'numero_conta', 'tipo', 'saldo', 'ativa', 'criada_em')
    list_filter = ('ativa', 'tipo', 'criada_em')
    search_fields = ('titular', 'cpf', 'numero_conta')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'titular', 'cpf')
    search_fields = ('titular', 'cpf')