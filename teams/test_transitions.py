import pytest
from django.urls import reverse

from teams.models import Membership, Team, TeamTransition
from users.models import User

pytestmark = pytest.mark.django_db

MEMBERSHIP_LIST = reverse("admin:teams_membership_changelist")
MEMBERSHIP_ADD = reverse("admin:teams_membership_add")


def change_url(membership):
    return reverse("admin:teams_membership_change", args=[membership.pk])


def delete_url(membership):
    return reverse("admin:teams_membership_delete", args=[membership.pk])


# --- fixtures ---
@pytest.fixture
def team():
    return Team.objects.create(name="Support")


@pytest.fixture
def admin(client):
    """A superuser, already logged in."""
    user = User.objects.create_superuser("admin@example.com")
    client.force_login(user)
    return user


@pytest.fixture
def staff():
    return User.objects.create_user("staff@example.com", is_staff=True)


@pytest.fixture
def membership(team, staff):
    return Membership.objects.create(user=staff, team=team)


# --- what goes to the history ---
def test_adding_member_is_recorded(client, admin, team, staff):
    client.post(MEMBERSHIP_ADD, {"user": staff.pk, "team": team.pk})

    transition = TeamTransition.objects.get()
    assert transition.user == staff
    assert transition.from_team == ""
    assert transition.to_team == "Support"
    assert transition.changed_by == admin


def test_removing_member_is_recorded(client, admin, staff, membership):
    client.post(delete_url(membership), {"post": "yes"})

    transition = TeamTransition.objects.get()
    assert transition.user == staff
    assert transition.from_team == "Support"
    assert transition.to_team == ""


def test_removing_with_delete_selected_is_recorded(client, admin, membership):
    client.post(
        MEMBERSHIP_LIST,
        {
            "action": "delete_selected",
            "_selected_action": [membership.pk],
            "post": "yes",
        },
    )

    assert TeamTransition.objects.get().from_team == "Support"


def test_moving_member_is_recorded(client, admin, staff, membership):
    other_team = Team.objects.create(name="BI")

    client.post(change_url(membership), {"user": staff.pk, "team": other_team.pk})

    transition = TeamTransition.objects.get()
    assert transition.from_team == "Support"
    assert transition.to_team == "BI"


def test_changing_lead_mark_is_not_recorded(client, admin, team, staff, membership):
    client.post(
        change_url(membership),
        {"user": staff.pk, "team": team.pk, "is_lead": "on"},
    )

    membership.refresh_from_db()
    assert membership.is_lead
    assert not TeamTransition.objects.exists()


# --- how the history is shown ---
def test_history_keeps_team_name_after_rename(client, admin, team, staff):
    client.post(MEMBERSHIP_ADD, {"user": staff.pk, "team": team.pk})

    team.name = "Customer care"
    team.save()

    assert TeamTransition.objects.get().to_team == "Support"


def test_staff_page_shows_history(client, admin, team, staff):
    client.post(MEMBERSHIP_ADD, {"user": staff.pk, "team": team.pk})

    page = client.get(reverse("admin:users_user_change", args=[staff.pk]))

    assert "Team history" in page.text
    assert "Support" in page.text
