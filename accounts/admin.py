from django.contrib import admin
from django.http import HttpRequest
from django.utils.translation import gettext_lazy as _

from .forms import KeystoneAdminAuthenticationForm
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # generic only in stubs
    """Read-only view of the Keystone identity plus an emergency active switch.

    Identity attributes and roles are owned by Keystone and are refreshed at
    every login, so they are not editable here. ``is_active`` stays editable so
    an operator can block a compromised account immediately.
    """

    list_display = (
        "username",
        "domain_name",
        "email",
        "display_name",
        "is_active",
        "is_staff",
        "is_superuser",
    )
    list_filter = ("is_active", "is_staff", "is_superuser", "domain_name")
    search_fields = ("username", "email", "display_name", "domain_name", "id")
    ordering = ("username",)
    readonly_fields = (
        "id",
        "username",
        "domain_id",
        "domain_name",
        "email",
        "display_name",
        "date_joined",
        "last_login",
        "is_staff",
        "is_superuser",
        "groups",
        "user_permissions",
    )
    fieldsets = (
        (
            None,
            {
                "fields": ("id", "username", "domain_name", "domain_id", "email", "display_name"),
            },
        ),
        (
            _("Status"),
            {
                "fields": ("is_active", "date_joined", "last_login"),
                "description": _(
                    "Clear the active flag to block sign-in immediately. "
                    "Keystone remains the source of truth for the identity."
                ),
            },
        ),
        (
            _("Roles and permissions"),
            {
                "fields": ("is_staff", "is_superuser", "groups", "user_permissions"),
                "description": _(
                    "Derived from Keystone roles configured with KEYSTONE_STAFF_ROLES, "
                    "KEYSTONE_SUPERUSER_ROLES, and KEYSTONE_ROLE_MAP."
                ),
            },
        ),
    )

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: User | None = None) -> bool:
        return False


# The admin signs in through the same Keystone backend, and its form must turn
# a Keystone outage into a validation error rather than a 500.
admin.site.login_form = KeystoneAdminAuthenticationForm
