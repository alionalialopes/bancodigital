from django.contrib import admin

from .models import Cliente, Conta


@admin.register(Conta)
class ContaAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente_titular', 'cliente_cpf', 'numero_conta', 'tipo', 'saldo', 'ativa', 'criada_em')
    list_filter = ('ativa', 'tipo', 'criada_em')
    search_fields = ('cliente__titular', 'cliente__cpf', 'numero_conta')
    list_select_related = ('cliente',)

    @admin.display(description='Titular', ordering='cliente__titular')
    def cliente_titular(self, obj):
        return obj.cliente.titular

    @admin.display(description='CPF', ordering='cliente__cpf')
    def cliente_cpf(self, obj):
        return obj.cliente.cpf

@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('id', 'titular', 'cpf')
    search_fields = ('titular', 'cpf')