from django.conf import settings
from django.db import models
from django.utils import timezone


class Workspace(models.Model):
    """Bir ziyaretçiye ait, birbirinden yalıtılmış veri alanı.

    Her ziyaretçi için geçici bir kullanıcı açılır ve çalışma alanı ona bire bir
    bağlanır. Kullanıcı silindiğinde çalışma alanı ve içindeki bütün kayıtlar
    CASCADE ile birlikte silinir.
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='workspace')
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(default=timezone.now, db_index=True)
    # Örnek verinin üretildiği dil; arayüz dili değişirse ziyaretçiye sıfırlama önerilir.
    language = models.CharField(max_length=8, default='tr')

    def __str__(self):
        return f'Çalışma alanı #{self.pk}'


class WorkspaceQuerySet(models.QuerySet):
    def for_workspace(self, workspace):
        return self.filter(workspace=workspace)


class WorkspaceModel(models.Model):
    """Çalışma alanına ait bütün iş modellerinin tabanı."""

    workspace = models.ForeignKey(Workspace, on_delete=models.CASCADE, editable=False, related_name='+')

    objects = WorkspaceQuerySet.as_manager()

    class Meta:
        abstract = True
