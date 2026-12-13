from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.utils.crypto import constant_time_compare

from .models import AppSetting


PASSWORD_KEY = "simple_user_password_hash"
ADMIN_PASSWORD_KEY = "simple_admin_password_hash"
_CREDENTIALS = {
    "user": (PASSWORD_KEY, "SIMPLE_PASSWORD_USER"),
    "admin": (ADMIN_PASSWORD_KEY, "SIMPLE_PASSWORD_ADMIN"),
}


def check_shared_password(role, password):
    if not password:
        return False
    key, fallback_setting = _CREDENTIALS[role]
    encoded = AppSetting.objects.filter(key=key, site="").values_list(
        "text_value", flat=True
    ).first()
    if encoded is not None:
        return check_password(password, encoded)
    return constant_time_compare(password, getattr(settings, fallback_setting) or "")


def set_shared_password(role, password):
    key, _ = _CREDENTIALS[role]
    AppSetting.objects.update_or_create(
        key=key, site="", defaults={"text_value": make_password(password)}
    )
