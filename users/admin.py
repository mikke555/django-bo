import csv

from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.http import HttpResponse

from core.audit import ViewLoggingMixin
from teams.admin import TeamTransitionInline

from .models import User


@admin.register(User)
class UserAdmin(ViewLoggingMixin, BaseUserAdmin):
    search_fields = ("email",)
    ordering = ("email",)
    list_filter = ("is_superuser", "is_staff", "is_active", "is_blocked")
    list_display = (
        "email",
        "name",
        "is_staff",
        "is_active",
        "is_blocked",
        "created_at",
    )

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("name",)}),
        ("Status", {"fields": ("is_active", "is_blocked")}),
        (
            "Permissions",
            {"fields": ("is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important dates", {"fields": ("last_login", "created_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "name", "password1", "password2"),
            },
        ),
    )
    readonly_fields = ("last_login", "created_at", "is_blocked")
    actions = ("block_customers", "unblock_customers", "export_customers")

    def get_inlines(self, request, obj):
        if obj is not None and obj.is_staff:
            return (TeamTransitionInline,)
        return ()

    def has_block_permission(self, request):
        return request.user.has_perm("users.block_customer")

    def has_unblock_permission(self, request):
        return request.user.has_perm("users.unblock_customer")

    def has_export_permission(self, request):
        return request.user.has_perm("users.export_customer")

    @admin.action(permissions=["block"], description="Block selected customers")
    def block_customers(self, request, queryset):
        count = 0
        for user in queryset.filter(is_staff=False, is_blocked=False):
            user.is_blocked = True
            user.save(update_fields=["is_blocked"])
            self.log_change(request, user, "Blocked customer")
            count += 1
        self.message_user(request, f"Blocked {count} customer(s).", messages.SUCCESS)

    @admin.action(permissions=["unblock"], description="Unblock selected customers")
    def unblock_customers(self, request, queryset):
        count = 0
        for user in queryset.filter(is_staff=False, is_blocked=True):
            user.is_blocked = False
            user.save(update_fields=["is_blocked"])
            self.log_change(request, user, "Unblocked customer")
            count += 1
        self.message_user(request, f"Unblocked {count} customer(s).", messages.SUCCESS)

    @admin.action(permissions=["export"], description="Export selected customers (CSV)")
    def export_customers(self, request, queryset):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="customers.csv"'
        writer = csv.writer(response)
        writer.writerow(
            ["id", "email", "name", "is_active", "is_blocked", "created_at"]
        )
        for user in queryset.filter(is_staff=False):
            writer.writerow(
                [
                    user.pk,
                    user.email,
                    user.name,
                    user.is_active,
                    user.is_blocked,
                    user.created_at.isoformat(),
                ]
            )
            self.log_change(request, user, "Exported customer data")
        return response
