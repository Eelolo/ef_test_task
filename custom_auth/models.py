import secrets
from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

from user.models import Role


class UserSession(models.Model):
    user = models.ForeignKey(
        "user.User",
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    access_token = models.CharField(max_length=64, unique=True)
    refresh_token = models.CharField(max_length=64, unique=True)

    created_at = models.DateTimeField(auto_now_add=True)

    access_expires_at = models.DateTimeField()
    refresh_expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-created_at"]

    @classmethod
    def create_session(cls, user):
        now = timezone.now()

        return cls.objects.create(
            user=user,
            access_token=secrets.token_urlsafe(48),
            refresh_token=secrets.token_urlsafe(48),
            access_expires_at=now
            + timedelta(minutes=settings.ACCESS_TOKEN_LIFETIME_MINUTES),
            refresh_expires_at=now
            + timedelta(days=settings.REFRESH_TOKEN_LIFETIME_DAYS),
        )

    def __str__(self):
        return f"session {self.pk} (user {self.user_id})"

    def is_access_expired(self) -> bool:
        return timezone.now() > self.access_expires_at

    def is_refresh_expired(self) -> bool:
        return timezone.now() > self.refresh_expires_at


class AccessRule(models.Model):
    role = models.ForeignKey(
        Role, on_delete=models.CASCADE, related_name="access_rules"
    )
    resource = models.CharField(max_length=100)
    action = models.CharField(max_length=50)

    class Meta:
        unique_together = ("role", "resource", "action")

    def __str__(self):
        return f"{self.role.name}: {self.resource}:{self.action}"
