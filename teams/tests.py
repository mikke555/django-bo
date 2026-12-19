import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from teams.models import Membership, Team
from users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def team():
    return Team.objects.create(name="Support")


@pytest.fixture
def staff():
    return User.objects.create_user("staff@example.com", is_staff=True)


def test_user_can_be_in_only_one_team(team, staff):
    other_team = Team.objects.create(name="BI")
    Membership.objects.create(user=staff, team=team)

    with pytest.raises(IntegrityError):
        Membership.objects.create(user=staff, team=other_team)


def test_customer_cannot_be_a_member(team):
    customer = User.objects.create_user("customer@example.com")

    with pytest.raises(ValidationError):
        Membership(user=customer, team=team).full_clean()


def test_staff_can_be_a_member(team, staff):
    Membership(user=staff, team=team).full_clean()
