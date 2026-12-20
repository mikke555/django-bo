import pytest
from django.contrib.admin.models import CHANGE, LogEntry
from django.contrib.auth.models import Group, Permission
from django.urls import reverse

from core.audit import VIEW
from teams.models import Membership, Team
from users.models import User

pytestmark = pytest.mark.django_db


def user_page(user):
    return reverse("admin:users_user_change", args=[user.pk])


@pytest.fixture
def customer():
    return User.objects.create_user("customer@example.com")


@pytest.fixture
def staff(client):
    """A staff user without any permissions, already logged in."""
    user = User.objects.create_user("staff@example.com", is_staff=True)
    client.force_login(user)
    return user


def test_opening_a_page_is_logged_as_view(client, staff, customer):
    group = Group.objects.create(name="Viewers")
    group.permissions.add(Permission.objects.get(codename="view_user"))
    team = Team.objects.create(name="Support")
    team.groups.add(group)
    Membership.objects.create(user=staff, team=team)

    client.get(user_page(customer))

    entry = LogEntry.objects.get()
    assert entry.user == staff
    assert entry.object_id == str(customer.pk)
    assert entry.action_flag == VIEW
    assert entry.change_message == "Viewed"


def test_refused_page_is_not_logged(client, staff, customer):
    response = client.get(user_page(customer))

    assert response.status_code == 403
    assert not LogEntry.objects.exists()


def test_saving_is_logged_as_change_only(client, customer):
    client.force_login(User.objects.create_superuser("admin@example.com"))

    client.post(
        user_page(customer),
        {
            "email": customer.email,
            "name": "New name",
            "is_active": "on",
            "team_transitions-TOTAL_FORMS": "0",
            "team_transitions-INITIAL_FORMS": "0",
        },
    )

    customer.refresh_from_db()
    assert customer.name == "New name"
    assert LogEntry.objects.get().action_flag == CHANGE


def test_lead_opening_a_membership_is_logged(client, staff):
    team = Team.objects.create(name="Support")
    membership = Membership.objects.create(user=staff, team=team, is_lead=True)

    client.get(reverse("admin:teams_membership_change", args=[membership.pk]))

    entry = LogEntry.objects.get()
    assert entry.action_flag == VIEW
    assert entry.object_id == str(membership.pk)
