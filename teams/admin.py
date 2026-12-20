from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model

from core.audit import VIEW, ViewLoggingMixin

from . import services
from .history import with_acting_team
from .models import Membership, Team, TeamTransition


@admin.register(Team)
class TeamAdmin(ViewLoggingMixin, admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("groups",)


def get_lead_team(request):
    if not request.user.is_authenticated:
        return None
    # Asked several times per page, so the answer is kept on the request
    if not hasattr(request, "_lead_team"):
        membership = Membership.objects.filter(
            user=request.user, is_lead=True, team__is_active=True
        ).first()
        request._lead_team = membership.team if membership else None
    return request._lead_team


@admin.register(Membership)
class MembershipAdmin(ViewLoggingMixin, admin.ModelAdmin):
    """
    Superusers manage all memberships, a lead only their own team.
    Model permissions from groups are ignored.
    """

    list_display = ("user", "team", "is_lead", "joined_at")
    list_filter = ("team", "is_lead")
    search_fields = ("user__email",)

    def has_module_permission(self, request):
        return request.user.is_superuser or get_lead_team(request) is not None

    def has_view_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        team = get_lead_team(request)
        if team is None:
            return False
        return obj is None or obj.team == team

    def has_add_permission(self, request):
        return request.user.is_superuser or get_lead_team(request) is not None

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        if request.user.is_superuser:
            return True
        team = get_lead_team(request)
        if team is None:
            return False
        # A lead cannot remove a lead, themselves included
        return obj is None or (obj.team == team and not obj.is_lead)

    def get_queryset(self, request):
        queryset = super().get_queryset(request).select_related("user", "team")
        if request.user.is_superuser:
            return queryset
        return queryset.filter(team=get_lead_team(request))

    def get_fields(self, request, obj=None):
        if request.user.is_superuser or obj is not None:
            return ("user", "team", "is_lead")
        return ("user",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            # Staff only: a few hundred rows, customers are never displayed
            kwargs["queryset"] = (
                get_user_model().objects.filter(is_staff=True).order_by("email")
            )
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            obj.team = get_lead_team(request)
        services.save_membership(obj, changed_by=request.user)

    def delete_model(self, request, obj):
        services.delete_membership(obj, changed_by=request.user)

    def delete_queryset(self, request, queryset):
        for membership in queryset:
            services.delete_membership(membership, changed_by=request.user)


class TeamTransitionInline(admin.TabularInline):
    """Read-only team history, shown on a staff user's page."""

    model = TeamTransition
    fk_name = "user"
    fields = ("created_at", "from_team", "to_team", "changed_by")
    readonly_fields = fields
    extra = 0
    verbose_name_plural = "Team history"

    def has_view_permission(self, request, obj=None):
        return True

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("changed_by")


@admin.register(LogEntry)
class ActionLogAdmin(admin.ModelAdmin):
    """Every admin action with the acting user's team at that moment.
    Read-only, superusers only."""

    list_display = (
        "action_time",
        "user",
        "team",
        "action",
        "content_type",
        "object_repr",
        "get_change_message",
    )
    list_display_links = None
    list_filter = ("action_flag",)
    list_select_related = ("user", "content_type")
    search_fields = ("user__email", "object_repr")

    def get_queryset(self, request):
        return with_acting_team(super().get_queryset(request))

    @admin.display(description="Team")
    def team(self, entry):
        return entry.team_name or "-"

    @admin.display(description="Action", ordering="action_flag")
    def action(self, entry):
        if entry.action_flag == VIEW:
            return "View"
        return entry.get_action_flag_display()

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
