## Open questions

Each question comes with the assumption that the code follows until it is answered.

1. Can a team have several leads? Can it have none?
   **Assumed:** any number, including none.
2. Can a superuser be a member of a team?
   **Assumed:** yes. It does not change their rights.
3. What happens to a membership when a user loses `is_staff` or `is_active`?
   **Assumed:** the membership stays. An inactive user has no rights. A user
   without `is_staff` still gets the team's permissions but cannot sign in to
   the admin.
4. Can a lead remove themselves or another lead from the team?
   **Assumed:** no. Only a superuser removes a membership with the lead mark.
5. Can a lead take a member from another team?
   **Assumed:** no. A lead adds only staff who have no team; moving someone
   takes a superuser.
6. Should a lead still manage members while their team is deactivated?
   **Assumed:** no.
7. A staff user who has several groups today can be in only one team. Which
   team do they go to at rollout, and how do they keep both sets of rights?
   **Assumed:** rollout makes one team per set of groups. A user with the
   groups "Support agents" and "BI" goes to the team "BI + Support agents",
   which is linked to both groups. Nobody loses or gains rights that come
   from groups; the cost is teams that may not match the real org structure.
8. Do staff users without groups, and inactive staff users, get a team at
   rollout?
   **Assumed:** staff without groups get no team. Inactive staff are moved
   like everyone else.
9. Should every repeated view of the same page be logged?
   **Assumed:** yes, each one.
10. What counts as an "error in access" that must go to stderr?
    **Assumed:** a refused page (HTTP 403). The line is Django's own and
    names the page, not the user.

## Other decisions

- Only staff users can be team members. `Membership.clean()` checks the rule,
  so it applies to admin forms, not to direct `Membership.objects.create()` calls.
- A team with members cannot be deleted, only deactivated. A deactivated team
  gives no permissions; its memberships and its links to groups are kept.
- Groups and permissions assigned to a user directly give no rights, and the
  staff form no longer shows them. The rows stay in the database, so going
  back to Django's `ModelBackend` in the settings restores the old behaviour.
- Rollout order: run `move_staff_to_teams` on the previous release, where
  direct groups still work, then deploy this one. Nothing in the code enforces
  the order. If this release is deployed first, every staff user has no rights
  until the command runs.
- Rights that a staff user holds as direct permissions, outside any group,
  are not moved to a team and are lost at rollout.
- Access to memberships does not use Django's model permissions: a superuser
  can do everything, a lead can add and remove members of their own team,
  everyone else has no access. A group therefore cannot give anyone the right
  to set the lead mark.
- The team history records joining a team, leaving it and moving between
  teams, and who made each change. It does not record setting or removing the
  lead mark.
- Anyone who can open a staff user's page sees that user's team history.
- The history stores team names as text, so a line stays true after a team is
  renamed.
- The team shown next to a staff email in the action history is looked up in
  the team history: it is the last line for that user at or before the time of
  the action. Actions taken before the user had a team show no team.
- The list of all admin actions is open to superusers only. The history page
  of a single object shows the team to anyone who can open that page.
- Opening an object's page is logged with its own action type, "View",
  alongside Django's addition, change and deletion. A refused page (403) is
  not logged.
- Opening a list page is not logged: a list has no single object to attach
  the entry to.
- Exporting a customer is logged as a change with the message "Exported
  customer data", not as a view.

## Technical notes

- Team permissions are read with one query per HTTP request and kept on the
  user object, the same way Django's `ModelBackend` does it. A change of team,
  groups or team status takes effect on the user's next request.
- Per-object permissions are not supported, same as in `ModelBackend`.
- The user picker on the membership form lists staff users only. A partial
  index on `email` for rows with `is_staff` set keeps that query off the full
  user table. PostgreSQL and SQLite support partial indexes; MySQL does not.
- Memberships are saved and deleted through `teams/services.py`, which writes
  the history line in the same transaction. Code that calls
  `Membership.objects.create()` or `.delete()` directly skips the history, and
  that user's later actions then get a wrong team label in the action history.
- The rollout command `move_staff_to_teams` names a team after its groups,
  joined with " + ". A team name holds 100 characters and a group name up to
  150, and the command does not check the length: SQLite saves a longer name,
  PostgreSQL raises an error and the whole run is rolled back.
- If a team with that name already exists, the rollout command uses it as it
  is. An inactive team then gives the moved user no rights, and people already
  in the team get the groups the command links to it.
- `teams/templates/admin/object_history.html` is a copy of Django's template
  with the team added. Compare it with the original when upgrading Django.
- Every opened object page adds one row to the admin log. At real volume the
  log will need a retention rule or partitioning.
- `ViewLoggingMixin` switches view logging on per admin class. Users, teams
  and memberships have it; Django's own group pages do not.
- The action filter in the list of admin actions offers Django's three types
  only; views are shown in the list but cannot be filtered yet.
- Refused pages go to stderr through Django's `django.request` logger, set up
  in `LOGGING`. The same logger also reports missing pages (404) and server
  errors (500). An action hidden from a user who lacks the permission is not
  a 403 and is not reported.
- The three export commands write to stdout; redirect it to get a file. JSON
  output is JSON Lines, one object per line, so a large log is written row by
  row and never held in memory.
- `export_history` takes two dates and includes both days, in the server time
  zone (UTC). Django's log table has no index on the action time, so at real
  volume this export reads the whole table.
