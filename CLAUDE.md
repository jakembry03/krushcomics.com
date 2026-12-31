# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Django 6.1 personal site (krushcomics.com) with server-rendered templates, a SQLite database, and a small DRF API at `/api/v1/`. All content is managed through the Django admin. There is no frontend build step, no JS framework and no linter configured.

## Commands

```bash
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # settings.py requires DJANGO_SECRET_KEY (KeyError otherwise)

python manage.py runserver
python manage.py migrate
python manage.py createsuperuser
python manage.py drf_create_token <username>   # API token; POST also needs the model's add permission

# Tests (Django test runner, not pytest)
python manage.py test                                          # all
python manage.py test security                                 # one app
python manage.py test core.tests.ApiAuthenticationTests        # one class
python manage.py test core.tests.ApiAuthenticationTests.test_auth_check_requires_token

# What CI runs (.github/workflows/deploy-production.yml) — run before pushing to main
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

Every push to `main` deploys to production once CI passes (except documentation-only changes), so a missing migration or failing test blocks the deploy.

**Docs:** `docs/` is the public technical documentation, built with Zensical (`zensical.toml`) and published to docs.krushcomics.com by `.github/workflows/docs.yml`. When a change affects behavior described there (URLs, API, login, permissions, settings, deployment), update the matching page in the same branch. It is public, so leave out server addresses, server file paths and account names. Preview with `pip install -r requirements-docs.txt` and `zensical serve`; check with `zensical build --clean --strict`.

**Changelog:** add a short, plain-English entry under `Unreleased` in `CHANGELOG.md` with each notable change (site, API or deployment; not internal refactors or test-only changes). Only turn `Unreleased` into a numbered version when asked.

## Architecture

**Apps:** `core` (home, about pages, `SiteProfile`/`AboutSitePage` singleton-style content, base template, shared CSS/fonts, API auth check), `accounts` (login, two-step login, custom admin site), `thoughts` (`Review` + `Post`), `projects` (`Project`), `security` (`CTF` + `WriteUp`). Project config is in `krushcomics/`.

**Services layer:** each content app has a `services.py` with `get_latest_*()` helpers for the home page and hub carousels. Put shared feed queries there. Exception today: `core/views.py` and `projects/views.py` still inline the latest-projects query, so `get_latest_projects()` is unused; changing it alone has no effect.

**Heterogeneous feeds via `kind`:** `Review` and `Post` are separate models shown in one "thoughts" feed. Each model has a plain class attribute `kind` (`"review"` / `"post"`, not a DB field) that templates, the API serializer and URLs use to tell them apart. `newest_first(*querysets)` merges querysets in Python and sorts by `created_at` (so combined results are lists, not querysets). `security` uses the same pattern sorted by `published_at`. New Security sections (Labs, Research) plug in by giving the model `kind`, `published_at` and `get_absolute_url()`, then adding them to `security/services.py`.

**Legacy table names:** `Review` and `Post` were moved from old `reviews`/`posts` apps and keep `Meta.db_table = "reviews_review"` / `"posts_post"`. Don't drop these; `thoughts/migrations/0002_move_content_types.py` migrated content types so admin history and permissions survived.

**Write-up visibility:** `WriteUp` is hidden until `is_published` is set (CTFs forbid sharing solutions during events). Use `WriteUp.objects.published()` for public queries; staff can preview drafts. `save()` sets `published_at` the first time it's published. Write-up slugs are unique per CTF, not globally.

**Markdown safety:** write-up bodies render through `security/templatetags/security_markdown.py`, which escapes raw HTML and strips link/image URLs not using `http(s)://`, `mailto:`, `/` or `#`. Keep user-authored Markdown going through this filter; it has its own tests.

**Login and navbar:** `/login/` and `/logout/` are in `accounts/urls.py`; accounts are created in the admin (no sign-up). `_navbar.html` is shared with the admin and shows `login`, or `account`, `logout` and (for `is_staff`) `admin`, depending on `request.user`, so navbar style changes are needed in both `site.css` and `admin.css`. Redirects are set per view because `LOGIN_REDIRECT_URL`/`LOGOUT_REDIRECT_URL` would also affect the admin.

**Two-step login:** built on `django-otp`; the logic is in `accounts/mfa.py`. A correct password only stores a pending user in the session; `LoginCodeView` logs them in after a valid code, unless a signed cookie marks the browser as remembered. Never call `auth_login` for a user with a TOTP device without one of those. `KrushAdminSite` (`accounts/admin_site.py`, set through `accounts.admin_config.KrushAdminConfig` in `INSTALLED_APPS`) requires `request.user.is_verified()`, and its login page only redirects to `/login/`. In tests, `force_login` alone doesn't open the admin; also use `verify_session` from `accounts/tests.py`. Two-step login doesn't apply to API tokens.

**API:** class-based DRF `APIView`s in each app's `api.py` (one class per URL, one method per HTTP verb), aggregated by `krushcomics/api_urls.py`. Keep new endpoints in this style rather than `@api_view` functions or generic views/ViewSets. No DRF serializers: objects are hand-serialized to dicts (e.g. `serialize_thought`), and input is validated by hand. Conventions to keep:
- `TokenAuthentication` is the global default (`REST_FRAMEWORK` in settings). Read-only views use `permission_classes = [AllowAny]`; list+create views use DRF's `DjangoModelPermissionsOrAnonReadOnly` with a `queryset` set on the view (public GET; POST needs the model's `add_<model>` permission, so `is_staff` alone is not enough). Grant API users only the permissions they need.
- Thought routes are split by type: `thoughts/`, `thoughts/posts/[<pk>/]`, `thoughts/reviews/[<pk>/]`. Posts and reviews have separate ID spaces.
- Lists return `{"count": n, "results": [...]}`; validation errors return 400 with `{"errors": {field: message}}`; not-found returns 404 with `{"error": ...}`.
- Review `rating` is a `Decimal` from 0 to 10 with at most one decimal place. Project `github_url` must be `https://github.com/...` (or `www.`) with a non-empty path.

**Templates and styling:** `core/templates/core/base.html` is the root layout (`title`, `extra_css`, `content` blocks; includes `_navbar.html`). Shared UI components and color tokens live in `core/static/core/css/site.css`; per-app stylesheets add only app-specific rules. `templates/admin/base_site.html` restyles the Django admin with the site navbar and `core/css/admin.css`. Partials are prefixed with `_` (`_*_card.html`, `_*_carousel.html`).

**Static/media:** static files are served by WhiteNoise with `CompressedManifestStaticFilesStorage` and collected into `productionfiles/` (gitignored; don't edit it). Media (uploaded thumbnails) go to `DJANGO_MEDIA_ROOT` and are only served by Django when `DEBUG=True`.

**Testing pages:** CI doesn't run `collectstatic`, so a test that renders a template using `{% static %}` fails there under the manifest storage, even if it passes locally with a populated `productionfiles/`. Add the `@override_settings(STORAGES=...)` block used by `LoginTests`, `SecurityPageTests` and `ThoughtArchiveSearchTests`. API and model tests don't need it.

**Production:** Cloudflare DNS → Caddy (HTTPS) → Gunicorn → Django on Oracle Cloud. Deployment runs `sudo -n /usr/local/sbin/deploy-krushcomics` on a self-hosted runner; that script lives on the server, not in this repo. `SECURE_PROXY_SSL_HEADER` trusts `X-Forwarded-Proto` from Caddy.
