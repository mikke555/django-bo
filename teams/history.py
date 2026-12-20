from django.db.models import OuterRef, Subquery

from .models import TeamTransition


def with_acting_team(log_entries):
    """Add `team_name` to admin log entries: the team the acting user was in
    at the moment of the action, read from the team history.

    Empty or None means the user had no team then.
    """
    last_transition = TeamTransition.objects.filter(
        user=OuterRef("user"),
        created_at__lte=OuterRef("action_time"),
    ).order_by("-created_at", "-id")
    return log_entries.annotate(
        team_name=Subquery(last_transition.values("to_team")[:1])
    )
