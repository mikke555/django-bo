from django import template
from django.contrib.admin.models import LogEntry

from teams.history import with_acting_team

register = template.Library()


@register.simple_tag
def load_acting_teams(entries):
    """Set `team_name` on every log entry of a page, with one query."""
    entries = list(entries)
    names = dict(
        with_acting_team(
            LogEntry.objects.filter(pk__in=[entry.pk for entry in entries])
        ).values_list("pk", "team_name")
    )
    for entry in entries:
        entry.team_name = names.get(entry.pk) or ""
    return ""
