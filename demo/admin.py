"""Çalışma alanına göre yalıtılmış admin sitesi.

Yalıtım tek bir yerde, `WorkspaceAdmin` içinde uygulanır: liste ve detay
sorguları, yeni kayıtların sahipliği, ilişkili alan seçenekleri ve liste
filtreleri yalnızca ziyaretçinin kendi çalışma alanını görür.
"""
from django.contrib import admin
from django.contrib.admin import AdminSite
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _

from .services import end_demo

MAX_ROWS_PER_MODEL = 5000


class DemoAdminSite(AdminSite):
    site_header = _('Ön Muhasebe · Veri Girişi')
    site_title = _('Ön Muhasebe Demo')
    index_title = _('Kayıtlar')
    site_url = '/kasa'

    def has_permission(self, request):
        return super().has_permission(request) and getattr(request, 'workspace', None) is not None

    def login(self, request, extra_context=None):
        # Parolayla giriş yok; ziyaretçi karşılama sayfasından tek tıkla başlar.
        return redirect('admin:index' if self.has_permission(request) else 'landing')

    def logout(self, request, extra_context=None):
        if request.method == 'POST':
            end_demo(request)
        return redirect('landing')

    def password_change(self, request, extra_context=None):
        return redirect('admin:index')

    def password_change_done(self, request, extra_context=None):
        return redirect('admin:index')


admin_site = DemoAdminSite(name='admin')


class WorkspaceRelatedFilter(admin.RelatedFieldListFilter):
    """İlişkili alan filtresi: seçenekleri ziyaretçinin çalışma alanıyla sınırlar."""

    def field_choices(self, field, request, model_admin):
        return field.get_choices(include_blank=False, limit_choices_to={'workspace': request.workspace})


class WorkspaceAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).filter(workspace=request.workspace)

    def save_model(self, request, obj, form, change):
        obj.workspace = request.workspace
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        related = db_field.remote_field.model
        if 'queryset' not in kwargs and any(f.name == 'workspace' for f in related._meta.fields):
            kwargs['queryset'] = related._default_manager.filter(workspace=request.workspace)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def has_add_permission(self, request):
        if not super().has_add_permission(request):
            return False
        # Tek bir ziyaretçinin diski doldurmasını önleyen tavan.
        return self.model._default_manager.filter(workspace=request.workspace).count() < MAX_ROWS_PER_MODEL
