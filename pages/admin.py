from django.contrib import admin
from django.http import HttpRequest

from .models import WaitlistEntry


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):  # type: ignore[type-arg]  # generic only in stubs
    """Read-only waitlist view; deletion supports data-removal requests."""

    list_display = ("email", "source", "created_at")
    list_filter = ("source", "created_at")
    search_fields = ("email",)
    ordering = ("-created_at",)
    readonly_fields = ("email", "source", "created_at")

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: WaitlistEntry | None = None) -> bool:
        return False
