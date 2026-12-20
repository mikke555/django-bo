from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.core.management.base import CommandError

from teams.exports import ExportCommand


class Command(ExportCommand):
    help = "Export every admin action of one staff user."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument("--user", required=True, help="Email of the staff user.")

    def get_entries(self, user, **options):
        if not get_user_model().objects.filter(email=user).exists():
            raise CommandError(f"No user with email {user!r}.")
        return LogEntry.objects.filter(user__email=user)
