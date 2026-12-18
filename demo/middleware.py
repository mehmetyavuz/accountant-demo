import datetime

from django.utils import timezone

from .models import Workspace

TOUCH_INTERVAL = datetime.timedelta(seconds=60)


class WorkspaceMiddleware:
    """İsteğe ziyaretçinin çalışma alanını bağlar ve son etkinlik zamanını günceller."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.workspace = None
        if request.user.is_authenticated:
            try:
                workspace = request.user.workspace
            except Workspace.DoesNotExist:
                workspace = None
            if workspace is not None:
                now = timezone.now()
                # Her istekte yazmamak için dakikada en fazla bir kez güncellenir.
                if now - workspace.last_seen_at > TOUCH_INTERVAL:
                    Workspace.objects.filter(pk=workspace.pk).update(last_seen_at=now)
                    workspace.last_seen_at = now
                request.workspace = workspace
        return self.get_response(request)
