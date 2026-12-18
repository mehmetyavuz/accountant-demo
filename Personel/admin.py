from django.contrib import admin

from demo.admin import WorkspaceAdmin, WorkspaceRelatedFilter, admin_site

from .models import Avans, GirisCikis, Performans, Personel


@admin.register(Personel, site=admin_site)
class PersonelAdmin(WorkspaceAdmin):
    list_display = ['name', 'salary', 'is_manager', 'start_date', 'end_date']
    search_fields = ['name']


class PersonRecordAdmin(WorkspaceAdmin):
    list_filter = [('personel', WorkspaceRelatedFilter)]
    search_fields = ['personel__name', 'aciklama']
    list_select_related = ['personel']


@admin.register(GirisCikis, site=admin_site)
class GirisCikisAdmin(PersonRecordAdmin):
    list_display = ['personel', 'gun', 'giris_saati', 'cikis_saati', 'aciklama']
    date_hierarchy = 'gun'
    fields = ['personel', 'gun', 'giris_saati', 'cikis_saati', 'aciklama']

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'personel':
            kwargs['queryset'] = Personel.objects.filter(workspace=request.workspace, is_manager=False,
                                                         end_date__isnull=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(Avans, site=admin_site)
class AvansAdmin(PersonRecordAdmin):
    list_display = ['personel', 'avans', 'bankadan_mi', 'tarih', 'aciklama']
    date_hierarchy = 'tarih'
    fields = ['personel', 'avans', 'bankadan_mi', 'tarih', 'aciklama']


@admin.register(Performans, site=admin_site)
class PerformansAdmin(PersonRecordAdmin):
    list_display = ['personel', 'performans', 'tarih', 'aciklama']
    date_hierarchy = 'tarih'
    fields = ['personel', 'performans', 'tarih', 'aciklama']
