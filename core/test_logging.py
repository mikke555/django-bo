import logging
import sys

import pytest
from django.urls import reverse

from users.models import User

pytestmark = pytest.mark.django_db


def test_refused_page_is_reported_to_stderr(client, capsys, monkeypatch):
    handler = logging.getLogger("django.request").handlers[0]
    monkeypatch.setattr(handler, "stream", sys.stderr)
    staff = User.objects.create_user("staff@example.com", is_staff=True)
    client.force_login(staff)

    response = client.get(reverse("admin:teams_team_changelist"))

    assert response.status_code == 403
    assert (
        "Forbidden (Permission denied): /admin/teams/team/" in capsys.readouterr().err
    )
