# Features

## Pages

| URL                                     | Page                                       |
| --------------------------------------- | ------------------------------------------ |
| `/`                                     | Home                                       |
| `/about/`                               | About me                                   |
| `/about-this-site/`                     | A shorter, less technical tour of the site |
| `/thoughts/`                            | Thoughts hub                               |
| `/thoughts/archive/<kind>/`             | Archive: `posts`, `reviews` or `all`       |
| `/thoughts/review/<id>/`                | One review                                 |
| `/thoughts/post/<id>/`                  | One post                                   |
| `/projects/`                            | Projects hub                               |
| `/projects/archive/`                    | All projects                               |
| `/projects/<id>/`                       | One project                                |
| `/security/`                            | Security hub                               |
| `/security/writeups/`                   | All published write-ups                    |
| `/security/writeups/<ctf>/`             | One CTF event and its write-ups            |
| `/security/writeups/<ctf>/<challenge>/` | One write-up                               |
| `/security/labs/`, `/security/research/` | Placeholders for future sections          |
| `/login/`, `/account/`                  | Login and account security                 |
| `/admin/`                               | Content management                         |

## Thoughts

Reviews and posts share one feed. Reviews have a rating from 0 to 10, with one decimal place, and
appear as movie-poster cards.

Archives show 12 entries per page. Adding `?q=` searches titles and body text, so
`/thoughts/archive/reviews/?q=space` finds reviews that mention "space".

## Projects

Each project has a description, a GitHub link and a list of planned additions. The newest ones
appear in a carousel on the home page.

## Security write-ups

Write-ups are grouped by CTF (capture the flag) event. Each one records the category, difficulty,
tools used, a full walkthrough and the lessons learned. Search covers titles, summaries, body text,
tools and event names.

Most CTFs forbid sharing solutions while the event is running, so new write-ups are
[hidden until they are published](security.md#draft-write-ups).

URLs include both the event and the challenge, such as `/security/writeups/deadface-2026/<challenge>/`.
A challenge name only has to be unique within its event, since different events often reuse names.

## Admin

All content is managed in Django's admin, restyled to match the site. Only the styling, the site
navbar and the [login requirements](security.md#admin-access) are customized, so the built-in
search, filters, history and permissions work as usual.

## Accounts

Accounts are created in the admin; there is no public sign-up. The navbar shows `login` to visitors,
and `account` and `logout` to anyone logged in. Staff also see `admin`.
