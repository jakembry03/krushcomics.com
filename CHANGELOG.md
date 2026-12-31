# Changelog

Notable changes to KrushComics, newest first. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

Version numbers are `MAJOR.MINOR.PATCH`: new features raise the middle number, fixes raise the
last, and major or breaking changes raise the first. Versions up to 1.7.0 were assigned afterwards
from the git history, so they have no git tags.

## Unreleased

### Added

- This changelog.
- Two-step login with an authenticator app such as Microsoft Authenticator, plus single-use recovery
  codes. A browser can be remembered for 30 days so it doesn't ask for a code at every login.
- Account page for managing two-step login.
- Technical docs at [docs.krushcomics.com](https://docs.krushcomics.com).
- Link to the docs in the introduction on the About this site page.

### Changed

- Opening the admin now requires two-step login. Staff without it are asked to set it up first. API
  tokens are not affected.
- `/admin/login/` sends visitors to the site's own login page.
- Documentation-only changes no longer trigger a production deploy.

## 1.7.0 - 2026-12-30

### Added

- Login and logout pages for accounts created in the admin. ([#26])
- Automatic Claude code reviews on pull requests, and replies to `@claude` mentions. ([#27])

### Changed

- The navbar shows `login` to visitors, `logout` to logged-in users, and `admin` only to staff. ([#26])

## 1.6.0 - 2026-12-10

### Added

- API endpoints for a single post (`thoughts/posts/<id>/`) and a single review
  (`thoughts/reviews/<id>/`). ([#24])
- Public API lists of only posts or only reviews. ([#24])

### Changed

- Creating content through the API now needs the model's "add" permission. Being staff is no longer
  enough. ([#25])

### Removed

- **Breaking:** the API URLs `thoughts/post/<id>/` and `thoughts/review/<id>/`, replaced by the
  endpoints above. ([#24])

## 1.5.1 - 2026-11-25

### Fixed

- Searching the thoughts archive no longer crashes. ([#23])
- The API rejects invalid reviews with a `400` instead of saving them or crashing. ([#23])
- The API returns a `404` for a missing project instead of a `500`. ([#23])

## 1.5.0 - 2026-10-26

### Added

- Browser tab and home-screen icons. ([#22])

### Changed

- Redesigned the whole site in a dark, terminal style set in JetBrains Mono Nerd Font, with reviews
  shown as movie-poster cards. ([#18], [#19])
- New banner artwork with original characters, and a red accent color. ([#21])

## 1.4.0 - 2026-10-24

### Added

- API endpoints to create posts and reviews, for staff tokens only. ([#14])
- Projects API: list, view and create projects. ([#16], [#17])

### Changed

- Moved the existing API endpoints to Django REST Framework. ([#15])

## 1.3.0 - 2026-10-20

### Added

- Security section with CTF write-ups grouped by event, including search, Markdown formatting and
  drafts that stay hidden until published. ([#13])
- Placeholder pages for Labs and Research. ([#13])

## 1.2.0 - 2026-09-30

### Added

- Read-only API for thoughts at `/api/v1/`. ([#11])
- API token authentication, with an endpoint to check a token. ([#12])

## 1.1.0 - 2026-09-28

### Added

- About This Site page and a site-wide footer. ([#5])

### Changed

- Redesigned the home page around a KrushComics banner, with wider carousels. ([#8], [#9])
- Switched to a dark color scheme with an orange accent. ([#6], [#7])

### Removed

- The home page introduction section. ([#10])

## 1.0.0 - 2026-09-24

First version set up for production.

### Added

- Home and About pages, with a profile that can be edited in the admin.
- Thoughts: reviews with ratings and thumbnails, and posts, with a combined archive.
- Projects: project pages, an archive and a home page carousel.
- Django admin styled to match the site.
- Production settings, and automatic tests and deployment on every push to `main`. ([#1], [#2])

[#27]: https://github.com/jakembry03/krushcomics.com/pull/27
[#26]: https://github.com/jakembry03/krushcomics.com/pull/26
[#25]: https://github.com/jakembry03/krushcomics.com/pull/25
[#24]: https://github.com/jakembry03/krushcomics.com/pull/24
[#23]: https://github.com/jakembry03/krushcomics.com/pull/23
[#22]: https://github.com/jakembry03/krushcomics.com/pull/22
[#21]: https://github.com/jakembry03/krushcomics.com/pull/21
[#19]: https://github.com/jakembry03/krushcomics.com/pull/19
[#18]: https://github.com/jakembry03/krushcomics.com/pull/18
[#17]: https://github.com/jakembry03/krushcomics.com/pull/17
[#16]: https://github.com/jakembry03/krushcomics.com/pull/16
[#15]: https://github.com/jakembry03/krushcomics.com/pull/15
[#14]: https://github.com/jakembry03/krushcomics.com/pull/14
[#13]: https://github.com/jakembry03/krushcomics.com/pull/13
[#12]: https://github.com/jakembry03/krushcomics.com/pull/12
[#11]: https://github.com/jakembry03/krushcomics.com/pull/11
[#10]: https://github.com/jakembry03/krushcomics.com/pull/10
[#9]: https://github.com/jakembry03/krushcomics.com/pull/9
[#8]: https://github.com/jakembry03/krushcomics.com/pull/8
[#7]: https://github.com/jakembry03/krushcomics.com/pull/7
[#6]: https://github.com/jakembry03/krushcomics.com/pull/6
[#5]: https://github.com/jakembry03/krushcomics.com/pull/5
[#2]: https://github.com/jakembry03/krushcomics.com/pull/2
[#1]: https://github.com/jakembry03/krushcomics.com/pull/1
