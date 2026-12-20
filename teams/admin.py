from django.contrib import admin

from .models import Membership, Team


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name",)
    filter_horizontal = ("groups",)


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "team", "is_lead", "joined_at")
    list_filter = ("team", "is_lead")
    search_fields = ("user__email",)
    # A plain <select> would load every user into the page.
    autocomplete_fields = ("user",)
