# Design: team-based access

Staff users get their permissions from one team instead of from groups
assigned to each of them directly. Open questions and assumptions are in
[questions.md](questions.md).

## Spec

Three tables in the `teams` app:

- `Team` — name, description, `is_active`, and a many-to-many link to Django's groups
- `Membership` — the user, their team and the `is_lead` mark; the user is a `OneToOneField`, so nobody can be in two teams
- `TeamTransition` — one row per team change: who moved, from which team to which, who did it and when

**Permissions.** Two authentication backends replace Django's default one.
`LoginBackend` signs users in and ignores groups and permissions assigned to a
user directly. `TeamBackend` gives a user permissions based on their
team's groups. When a team is deactivated, its
members lose associated rights but retain the membership.

**Roles.** Two roles manage teams:

- **Superuser** — can do everything: creates teams, links groups to them, sets the lead mark
- **Lead** — can see their own team, add staff who have no team, remove members who are not leads

**History.** The admin keeps two histories:

- **Team history** — a `TeamTransition` row each time a staff user joins, leaves or changes a team; shown on that user's page
- **Action history** — Django's admin log, with the team the acting user was in at the time of the action

Team names are saved as text, so renaming a team does not change old records.

**Logging.** Opening an object's page is logged as a "View" action. A refused page (403) goes to stderr. Three
management commands export the log by staff user, by object and by period, as
JSON or CSV.

**Cost per request.** Team permissions take one query per request and are
kept on the user object. The user list runs the same queries as before. Opening any user's page adds one insert for the view entry. For a staff user,
the page also loads their team history; for a customer it does not.

## Rollout

Rights are given the new way before the old way is switched off:

1. **Add teams.** Direct groups keep working and rights from both add up, so
   nothing changes for anyone.
2. **Move.** `move_staff_to_teams` puts every staff user into a team with the
   same groups they had. A user with "Support agents" and "BI" goes to the
   team "BI + Support agents". `--dry-run` shows the result first.
3. **Switch off direct groups.** Only teams give rights. This is the state of
   the repository.

To roll back, change one line in `core/settings.py`:

```python
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",  # was teams.backends.LoginBackend
    "teams.backends.TeamBackend",
]
```

Direct groups are never deleted, so they work again as before. To edit them in the
admin again, also restore the `groups` and `user_permissions` fields in
`users/admin.py`.

## What could go wrong

| Risk                                                            | Effect                                                        | Answer                                                            |
| --------------------------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------- |
| Direct groups are switched off before the command runs          | every staff user has no rights                                | run the command first; nothing in the code enforces the order     |
| A user holds permissions directly, outside any group            | lost when direct groups are switched off                      | not handled; list such users before the switch                    |
| A user was put into a team by hand before the move              | the command skips them, and they keep only that team's rights | add nobody by hand until the command has run                      |
| Teams like "BI + Support agents" do not match the org structure | confusing names, more teams than expected                     | superusers regroup people afterwards                              |
| Code changes a membership without `teams/services.py`           | no history line, and wrong team labels on later actions       | the admin always uses the services; direct calls are not intended |
| The admin log grows with every opened page                      | a large table, slow export by period                          | needs a retention rule and an index on `action_time`              |

## Notes

- Only staff users can be team members. The rule is checked by application code, not by the database.
- A partial index on `email` for staff rows should prevent a full table scan once the user table is large enough.
- A team with members cannot be deleted, only deactivated.
- The list of all admin actions is open to superusers only.
- The team history does not record setting or removing the lead mark.
- View logging covers users, teams and memberships. List pages and Django's own group pages are not logged.
- Permissions per object are not supported, as in Django's own backend.
