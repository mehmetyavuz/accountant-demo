from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from demo.admin import WorkspaceAdmin, WorkspaceRelatedFilter, admin_site

from .models import Category, Plan, Transaction


@admin.register(Category, site=admin_site)
class CategoryAdmin(WorkspaceAdmin):
    list_display = ['name', 'kind', 'order', 'color', 'is_system']
    list_filter = ['kind']
    list_editable = ['order']
    fields = ['kind', 'name', 'color', 'order']

    def get_readonly_fields(self, request, obj=None):
        # Türü sonradan değiştirmek, kategorinin kayıtlarını gelirden gidere taşır.
        return ['kind'] if obj else []

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.is_system:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(Transaction, site=admin_site)
class TransactionAdmin(WorkspaceAdmin):
    list_display = ['date', 'category', 'kind', 'amount', 'description']
    list_filter = ['category__kind', ('category', WorkspaceRelatedFilter)]
    search_fields = ['description']
    date_hierarchy = 'date'
    list_select_related = ['category']
    fields = ['date', 'category', 'amount', 'description']

    @admin.display(description=_('Tür'), ordering='category__kind')
    def kind(self, obj):
        return obj.category.get_kind_display()

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'category':
            # Sistem kategorileri (ör. personel avansı) kendi kaynağından beslenir.
            kwargs['queryset'] = Category.objects.filter(workspace=request.workspace, is_system=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Plan, site=admin_site)
class PlanAdmin(WorkspaceAdmin):
    list_display = ['company', 'city', 'stage_label', 'total_price', 'date_first_meeting', 'date_submit']
    search_fields = ['company', 'city', 'authorized_person']
    fieldsets = [
        (None, {'fields': ['company', 'city', 'authorized_person', 'description', 'total_price']}),
        (_('Aşamalar'), {
            'description': _('Projenin aşaması, doldurulan en ileri tarihe göre belirlenir.'),
            'fields': ['date_first_meeting', 'date_offering', 'date_start', 'date_submit'],
        }),
        (None, {'fields': ['notes']}),
    ]

    @admin.display(description=_('Aşama'))
    def stage_label(self, obj):
        return dict(Plan.STAGES)[obj.stage]
