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
