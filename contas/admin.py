from django.contrib import admin

from .models import Cartao, Cliente, Conta, Transacao


class ContaInline(admin.TabularInline):
    """Mostra as contas dentro da página do cliente."""
    model = Conta
    extra = 0
    fields = ("numero_conta", "tipo", "saldo", "ativa")
    show_change_link = True


class CartaoInline(admin.TabularInline):
    """Mostra os cartões dentro da página da conta."""
    model = Cartao
    extra = 0


class TransacaoInline(admin.TabularInline):
    """Mostra o extrato dentro da página da conta (somente leitura)."""
    model = Transacao
    extra = 0
    fields = ("data_hora", "tipo", "valor", "saldo_apos", "descricao")
    readonly_fields = fields
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("id", "nome", "cpf", "email", "telefone", "data_nascimento")
    list_filter = ("data_nascimento",)
    search_fields = ("nome", "cpf", "email")
    inlines = [ContaInline]


@admin.register(Conta)
class ContaAdmin(admin.ModelAdmin):
    list_display = ("id", "numero_conta", "cliente", "tipo", "saldo", "ativa", "criada_em")
    list_filter = ("ativa", "tipo", "criada_em")
    search_fields = ("numero_conta", "cliente__nome", "cliente__cpf")
    list_select_related = ("cliente",)
    inlines = [CartaoInline, TransacaoInline]


@admin.register(Transacao)
class TransacaoAdmin(admin.ModelAdmin):
    """Somente leitura: o extrato só nasce de um depósito ou saque feito pela API."""
    list_display = ("id", "conta", "tipo", "valor", "saldo_apos", "data_hora")
    list_filter = ("tipo", "data_hora")
    search_fields = ("conta__numero_conta", "conta__cliente__nome", "descricao")
    list_select_related = ("conta__cliente",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Cartao)
class CartaoAdmin(admin.ModelAdmin):
    list_display = ("id", "numero", "conta", "tipo", "limite", "validade", "bloqueado")
    list_filter = ("tipo", "bloqueado", "validade")
    search_fields = ("numero", "conta__numero_conta", "conta__cliente__nome")
    list_select_related = ("conta__cliente",)
