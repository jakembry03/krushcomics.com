# KrushComics

Source for [krushcomics.com](https://krushcomics.com), a personal site built with Django. It holds
reviews and blog posts, a portfolio of development projects, and security work (CTF write-ups for
now). The look is a dark, terminal-style theme set in JetBrains Mono Nerd Font.

All content is managed through the Django admin. A small token-authenticated REST API at
`/api/v1/` exposes thoughts and projects and can create new ones.

**Read the docs at [docs.krushcomics.com](https://docs.krushcomics.com)**, or in this repository:

- [Architecture](docs/architecture.md): apps, data models and design decisions
- [Features](docs/features.md): every page and what it does
- [Security](docs/security.md): two-step login, permissions, drafts and safe Markdown
- [API](docs/api.md): endpoints, authentication and examples
- [Development and deployment](docs/development.md): settings, commands, tests and CI/CD
- [Changelog](CHANGELOG.md): version history

## Features

- **Home**: banner artwork with a terminal-style `whoami` / `ls` intro, plus horizontally scrolling
  carousels of the latest thoughts and projects.
- **About / About This Site**: profile page and a page on how the site is built and hosted, both
  editable from the admin.
- **Thoughts**: reviews (rated 0–10, shown as 2:3 poster cards) and posts, shown together as one
  "thoughts" feed. Archive pages for posts, reviews or both, with search and 12-per-page pagination.
- **Projects**: project cards with GitHub links and planned additions, plus a paginated archive.
- **Security**: CTF write-ups grouped by event, with category, difficulty, tools used, a
  Markdown-rendered walkthrough and lessons learned. Write-ups stay hidden until published (staff
  can preview drafts). Labs and Research are placeholder pages for now.
- **Login**: visitors can log in with accounts created in the admin (there is no public sign-up). The
  navbar shows the admin link only to staff accounts.
- **Two-step login**: codes from an authenticator app (TOTP), with recovery codes and an option to
  remember a browser for 30 days. Required to open the admin, optional for everyone else.
- **Admin**: the stock Django admin with KrushComics styling and the site navbar on top.
- **REST API**: public read endpoints, and create endpoints that need a token with permission to add
  that content.

## Tech stack

| Layer       | Tools                                                             |
| ----------- | ----------------------------------------------------------------- |
| Application | Python, Django 6.1, Django REST Framework, SQLite                 |
| Content     | Pillow (image uploads), Markdown (write-ups)                      |
| Static      | WhiteNoise (compressed, hashed static files)                      |
| Config      | python-dotenv (`.env` file)                                       |
| Production  | Oracle Cloud (Ubuntu), Gunicorn, Caddy (HTTPS + reverse proxy), Cloudflare DNS |
| CI/CD       | GitHub Actions with a self-hosted deployment runner               |

## Project structure

```
krushcomics/     Project settings, root URLconf, API URL router, WSGI/ASGI
core/            Home, About and About This Site pages; SiteProfile and AboutSitePage models;
                 site-wide templates (base, navbar), CSS, fonts, icons and banner images;
                 API auth check
thoughts/        Review and Post models, thoughts feed/archive/detail pages, thoughts API
accounts/        Login, logout, account page, two-step login, and the admin site that enforces it
projects/        Project model, projects list/archive/detail pages, projects API
security/        CTF and WriteUp models, security hub, write-up pages, safe Markdown filter
templates/admin/ Admin override (base_site.html) that adds the site navbar and admin.css
docs/            Source for docs.krushcomics.com, built with Zensical
.github/         Production, docs and Claude workflows
```

Shared UI components and color tokens live in `core/static/core/css/site.css`. Each app's
stylesheet only adds what is specific to that app.

## Local development

**Requirements:** Python 3.12+ (CI runs 3.12).

1. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   Gunicorn is only installed on non-Windows platforms. Use `runserver` locally.

2. Copy the example environment file and set a secret key:

   ```bash
   cp .env.example .env
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

3. Set up the database and an admin user:

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```

4. Run the development server:

   ```bash
   python manage.py runserver
   ```

   The site runs at http://127.0.0.1:8000/ and the admin at http://127.0.0.1:8000/admin/. Content
   such as the profile, About This Site text, thoughts, projects, CTFs and write-ups is added from
   the admin.

## Testing

```bash
python manage.py test
```

Every push to `main` that changes more than documentation runs the tests and, if they pass, deploys
to production.

## License

The bundled JetBrains Mono Nerd Font subsets are licensed under the SIL Open Font License 1.1 (see
`core/static/core/fonts/OFL.txt`).
