# Development and deployment

## Run it locally

You need Python 3.12 or newer.

```bash
git clone https://github.com/jakembry03/krushcomics.com.git
cd krushcomics.com
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Generate a secret key and put it in `.env` as `DJANGO_SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Then create the database and an admin account, and start the site:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

It runs at `http://127.0.0.1:8000/`. The first visit to the admin asks you to set up
[two-step login](security.md#two-step-login).

## Settings

Settings come from environment variables, or from `.env` during development.

| Variable               | Default               | Purpose                                      |
| ---------------------- | --------------------- | -------------------------------------------- |
| `DJANGO_SECRET_KEY`    | None, required        | Signs sessions and cookies                   |
| `DJANGO_DEBUG`         | `False`               | Debug pages, and serving uploads locally     |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | Host names the site answers to               |
| `DJANGO_DATABASE_PATH` | `db.sqlite3`          | Database file                                |
| `DJANGO_MEDIA_ROOT`    | `media`               | Folder for uploaded images                   |

In production, the database and uploads are stored outside the application code, so replacing the
code never touches them.

## Useful commands

| Command                                        | What it does                              |
| ---------------------------------------------- | ----------------------------------------- |
| `python manage.py test`                        | Run all tests                             |
| `python manage.py test security`               | Run one app's tests                       |
| `python manage.py drf_create_token <username>` | Create an API token                       |
| `python manage.py reset_mfa <username>`        | Remove a locked-out user's two-step login |

## Tests

The tests focus on behavior that would be costly to get wrong: who can log in and open the admin, who
can create content, what the API accepts, which write-ups are visible, and what the Markdown filter
lets through.

!!! note "Testing pages"

    Production gives static files hashed names, which only exist after `collectstatic` has run.
    Page tests switch to plain static storage so they pass on a fresh checkout.

## From change to production

```mermaid
flowchart LR
    A[Branch] --> B[Pull request]
    B --> C[Claude review]
    C --> D[Merge to main]
    D --> E[Checks and tests]
    E -->|pass| F[Deploy]
    E -->|fail| X[Stop]
```

1. Work happens on a branch and goes through a pull request, which gets an automatic code review from
   Claude. The review is advice and doesn't block merging.
2. Merging to `main` starts the production workflow. GitHub's servers run Django's checks, look for
   missing migrations, apply all migrations to an empty database and run the tests.
3. If everything passes, a runner on the production server deploys the new version. If anything
   fails, production stays as it was.

**Two kinds of runner.** Tests run on GitHub's machines. Only the deploy step runs on the production
server, and all it does is start the deployment script.

**One at a time.** Deployments queue instead of overlapping, and one that has started is never
cancelled halfway.

Changes that only touch documentation skip the production deploy.

## These docs

The docs are Markdown files in the `docs/` folder, built with [Zensical](https://zensical.org/) and
hosted on GitHub Pages. They are separate from the application, so they stay available if the site is
down.

To preview changes:

```bash
pip install -r requirements-docs.txt
zensical serve
```
