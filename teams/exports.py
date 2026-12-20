import csv
import json

from django.core.management.base import BaseCommand

from core.audit import VIEW
from teams.history import with_acting_team

COLUMNS = (
    "time",
    "user",
    "team",
    "action",
    "model",
    "object_id",
    "object",
    "message",
)


def to_row(entry):
    content_type = entry.content_type
    model = f"{content_type.app_label}.{content_type.model}" if content_type else ""
    if entry.action_flag == VIEW:
        action = "View"
    else:
        action = entry.get_action_flag_display()
    return {
        "time": entry.action_time.isoformat(),
        "user": entry.user.email,
        "team": entry.team_name or "",
        "action": action,
        "model": model,
        "object_id": entry.object_id,
        "object": entry.object_repr,
        "message": entry.get_change_message(),
    }


class ExportCommand(BaseCommand):
    """Base for the export commands: a subclass only picks the log entries."""

    def add_arguments(self, parser):
        parser.add_argument("--format", choices=("json", "csv"), default="json")

    def get_entries(self, **options):
        raise NotImplementedError

    def handle(self, *args, format, **options):
        entries = (
            with_acting_team(self.get_entries(**options))
            .select_related("user", "content_type")
            .order_by("action_time", "id")
        )
        rows = (to_row(entry) for entry in entries.iterator())

        if format == "csv":
            writer = csv.DictWriter(self.stdout, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        else:
            for row in rows:
                self.stdout.write(json.dumps(row, ensure_ascii=False))
