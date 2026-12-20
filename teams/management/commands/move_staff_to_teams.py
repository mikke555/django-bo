from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Membership, Team
from teams.services import save_membership


class Command(BaseCommand):
    help = "Put staff users into teams made from their directly assigned groups."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would change and save nothing.",
        )

    @transaction.atomic
    def handle(self, *args, dry_run, **options):
        # Staff who have groups and no team yet, so a second run changes nothing.
        staff = (
            get_user_model()
            .objects.filter(is_staff=True, membership=None, groups__isnull=False)
            .distinct()
            .order_by("email")
        )
        for user in staff:
            # A user can be in one team only, so the team carries all their groups.
            # Users with the same set of groups land in the same team.
            groups = list(user.groups.order_by("name"))
            team, _ = Team.objects.get_or_create(
                name=" + ".join(group.name for group in groups)
            )
            team.groups.add(*groups)
            save_membership(Membership(user=user, team=team), changed_by=None)
            self.stdout.write(f"{user.email}: team {team.name!r}")

        if dry_run:
            transaction.set_rollback(True)
            self.stdout.write("Dry run: nothing was saved.")
