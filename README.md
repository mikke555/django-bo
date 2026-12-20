# Django back-office

A Django admin where staff users get their permissions through teams.
Built with Django 5.2 (LTS) and PostgreSQL on Python 3.14.

The design is described in [docs/design.md](docs/design.md), open questions
and assumptions in [docs/questions.md](docs/questions.md).

## Requirements

- [Docker Desktop](https://www.docker.com/products/docker-desktop)
- [uv](https://docs.astral.sh/uv/#installation) and Python 3.14, installed with `uv python install 3.14`

## Run locally

```bash
cp .env.example .env                  # database settings
docker compose up -d                  # start PostgreSQL
uv sync                               # install dependencies
uv run manage.py migrate              # apply migrations
uv run manage.py seed                 # load demo data: groups, staff, customers
uv run manage.py move_staff_to_teams  # put staff into teams
uv run manage.py runserver            # admin at http://127.0.0.1:8000/admin/
```

The seed data is the "before" state: staff have groups assigned directly and
no teams. `move_staff_to_teams` puts staff members into a team with the same
rights they had before. Add `--dry-run` to see the changes without saving.

## Walkthrough

1. Sign in as `admin@example.com`. Under **Teams** there are three teams, each linked to its groups.
2. Under **Memberships**, open Anna and tick **Is lead**.
3. Sign in as `anna@example.com`. She sees **Memberships** but not **Teams**, and only her own team, "Support agents".
4. Add a membership for Eva, who has no team yet.
5. Open `/admin/teams/team/` as Anna: the page is refused, and the server console prints `Forbidden (Permission denied)`.
6. Sign in as the admin again. **Log entries** lists every action with the acting user's team; Anna's are marked "Support agents".
7. Open Eva under **Users**: the **Team history** block shows who put her into the team and when.
8. Deactivate the team "BI", then sign in as `clara@example.com`: she no longer has access to users.

## Exports

```bash
uv run manage.py export_staff_activity --user anna@example.com
uv run manage.py export_object_history --model users.user --id 7
uv run manage.py export_history --from 2026-12-01 --to 2026-12-20
```

Each command writes to stdout and takes `--format json` (default, one object per line) or `--format csv`.

## Testing

Tests need PostgreSQL running; pytest-django creates a separate test database.

```bash
uv run pytest
```

## Development

Format and lint:

```bash
uv run ruff format
uv run ruff check
```
