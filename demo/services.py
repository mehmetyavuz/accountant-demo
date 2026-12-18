"""Çalışma alanı yaşam döngüsü: başlat, sıfırla, bitir, süresi dolanları temizle."""
import datetime
import secrets

from django.conf import settings
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.contrib.sessions.models import Session
from django.db import transaction
from django.utils import translation
from django.utils import timezone

from muhasebe.models import Category, Plan, Transaction
from Personel.models import Avans, GirisCikis, Performans, Personel

from .models import Workspace
from .seed import seed_workspace

DEMO_GROUP = 'Demo'
# Silme sırası önemli: Transaction.category RESTRICT olduğu için kayıtlar kategorilerden önce silinir.
BUSINESS_MODELS = [Transaction, Category, GirisCikis, Avans, Performans, Personel, Plan]
BACKEND = 'django.contrib.auth.backends.ModelBackend'


def demo_group():
    """Demo kullanıcılarının grubu: yalnızca iş modellerinde yetki, kullanıcı yönetimi yok."""
    group, _ = Group.objects.get_or_create(name=DEMO_GROUP)
    content_types = ContentType.objects.get_for_models(*BUSINESS_MODELS).values()
    wanted = set(Permission.objects.filter(content_type__in=content_types).values_list('pk', flat=True))
    if set(group.permissions.values_list('pk', flat=True)) != wanted:
        group.permissions.set(wanted)
    return group


def cleanup_expired(now=None):
    """Boşta kalma süresi dolmuş çalışma alanlarını ve süresi geçmiş oturumları siler."""
    now = now or timezone.now()
    cutoff = now - datetime.timedelta(minutes=settings.DEMO_IDLE_MINUTES)
    expired = get_user_model().objects.filter(workspace__last_seen_at__lt=cutoff)
    count = expired.count()
    if count:
        expired.delete()
    Session.objects.filter(expire_date__lt=now).delete()
    return count


def enforce_capacity():
    """Tavan doluysa yeni çalışma alanına yer açmak için en uzun süredir boşta olanları siler."""
    overflow = Workspace.objects.count() - settings.DEMO_MAX_WORKSPACES + 1
    if overflow > 0:
        oldest = Workspace.objects.order_by('last_seen_at').values_list('user_id', flat=True)[:overflow]
        get_user_model().objects.filter(pk__in=list(oldest)).delete()


@transaction.atomic
def create_workspace(today=None, language=None):
    user = get_user_model()(username=f'demo-{secrets.token_hex(6)}', first_name='Demo', is_staff=True)
    user.set_unusable_password()
    user.save()
    user.groups.add(demo_group())
    workspace = Workspace.objects.create(user=user)
    seed_workspace(workspace, today=today, language=language)
    return workspace


def start_demo(request):
    cleanup_expired()
    enforce_capacity()
    workspace = create_workspace(language=translation.get_language())
    login(request, workspace.user, backend=BACKEND)
    return workspace


@transaction.atomic
def reset_workspace(workspace, today=None, language=None):
    for model in BUSINESS_MODELS:
        model.objects.filter(workspace=workspace).delete()
    LogEntry.objects.filter(user=workspace.user).delete()
    seed_workspace(workspace, today=today, language=language)


def end_demo(request):
    """Oturumu kapatır ve ziyaretçinin bütün verisini siler."""
    user = request.user
    workspace = getattr(request, 'workspace', None)
    logout(request)
    if workspace is not None:
        user.delete()
