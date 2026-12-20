import pytest
from django.urls import reverse

from teams.models import Membership, Team
from users.models import User

pytestmark = pytest.mark.django_db

MEMBERSHIP_LIST = reverse("admin:teams_membership_changelist")
MEMBERSHIP_ADD = reverse("admin:teams_membership_add")


def change_url(membership):
    return reverse("admin:teams_membership_change", args=[membership.pk])


def delete_url(membership):
    return reverse("admin:teams_membership_delete", args=[membership.pk])


def make_staff(email, team=None, is_lead=False):
    user = User.objects.create_user(email, is_staff=True)
    if team is not None:
        Membership.objects.create(user=user, team=team, is_lead=is_lead)
    return user


# --- fixtures ---
@pytest.fixture
def team():
    return Team.objects.create(name="Support")


@pytest.fixture
def other_team():
    return Team.objects.create(name="BI")


@pytest.fixture
def lead(client, team):
    """The lead of `team`, already logged in."""
    user = make_staff("lead@example.com", team, is_lead=True)
    client.force_login(user)
    return user


@pytest.fixture
def member(team):
    return make_staff("member@example.com", team)


@pytest.fixture
def outsider(other_team):
    return make_staff("outsider@example.com", other_team)


# --- what a lead can do ---
def test_lead_sees_only_own_team(client, lead, member, outsider):
    response = client.get(MEMBERSHIP_LIST)

    shown = [membership.user for membership in response.context["cl"].result_list]
    assert sorted(shown, key=lambda user: user.email) == [lead, member]


def test_lead_adds_member_to_own_team(client, lead, team):
    newcomer = make_staff("newcomer@example.com")

    client.post(MEMBERSHIP_ADD, {"user": newcomer.pk})

    assert newcomer.membership.team == team


def test_lead_removes_member(client, lead, member):
    client.post(delete_url(member.membership), {"post": "yes"})

    assert not Membership.objects.filter(user=member).exists()


# --- what a lead cannot do ---
def test_lead_cannot_choose_team_or_lead_mark(client, lead, team, other_team):
    newcomer = make_staff("newcomer@example.com")

    client.post(
        MEMBERSHIP_ADD,
        {"user": newcomer.pk, "team": other_team.pk, "is_lead": "on"},
    )

    assert newcomer.membership.team == team
    assert not newcomer.membership.is_lead


def test_lead_cannot_change_membership(client, lead, member, team):
    response = client.post(
        change_url(member.membership),
        {"user": member.pk, "team": team.pk, "is_lead": "on"},
    )

    assert response.status_code == 403
    member.membership.refresh_from_db()
    assert not member.membership.is_lead


def test_lead_cannot_remove_a_lead(client, lead):
    response = client.post(delete_url(lead.membership), {"post": "yes"})

    assert response.status_code == 403
    assert Membership.objects.filter(user=lead).exists()


def test_lead_cannot_remove_member_of_other_team(client, lead, outsider):
    client.post(delete_url(outsider.membership), {"post": "yes"})

    assert Membership.objects.filter(user=outsider).exists()


# --- who is not a lead ---
def test_member_has_no_access(client, member):
    client.force_login(member)

    assert client.get(MEMBERSHIP_LIST).status_code == 403
    assert client.get(MEMBERSHIP_ADD).status_code == 403


def test_lead_of_inactive_team_has_no_access(client, lead, team):
    team.is_active = False
    team.save()

    assert client.get(MEMBERSHIP_LIST).status_code == 403


def test_superuser_sets_lead_mark(client, member, team):
    client.force_login(User.objects.create_superuser("admin@example.com"))

    client.post(
        change_url(member.membership),
        {"user": member.pk, "team": team.pk, "is_lead": "on"},
    )

    member.membership.refresh_from_db()
    assert member.membership.is_lead


def test_login_page_opens_for_anonymous_user(client):
    assert client.get(reverse("admin:login")).status_code == 200
