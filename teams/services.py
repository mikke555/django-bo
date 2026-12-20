from django.db import transaction

from .models import Membership, TeamTransition


@transaction.atomic
def save_membership(membership, changed_by):
    old = Membership.objects.filter(pk=membership.pk).select_related("team").first()
    old_team_name = old.team.name if old else ""

    membership.full_clean()
    membership.save()

    if old_team_name != membership.team.name:
        TeamTransition.objects.create(
            user=membership.user,
            from_team=old_team_name,
            to_team=membership.team.name,
            changed_by=changed_by,
        )


@transaction.atomic
def delete_membership(membership, changed_by):
    TeamTransition.objects.create(
        user=membership.user,
        from_team=membership.team.name,
        to_team="",
        changed_by=changed_by,
    )
    membership.delete()
