# KrushComics Docs

[krushcomics.com](https://krushcomics.com) is a personal site for reviews and blog posts, development
projects, and security write-ups. These docs explain how it is built, why it is built that way, and
how it gets from a pull request to production.

It is a server-rendered [Django](https://www.djangoproject.com/) application with a small REST API.
There is no JavaScript framework and no frontend build step.

## How a request travels

```mermaid
flowchart LR
    B[Browser] -->|HTTPS| C[Caddy]
    C -->|HTTP| G[Gunicorn]
    G --> D[Django]
    D --> S[(SQLite)]
    C --> M[Uploaded images]
```

1. **Cloudflare** answers the DNS lookup for the domain.
2. **Caddy** handles HTTPS and passes application requests on. It also serves uploaded images.
3. **Gunicorn** runs the Django application.
4. **Django** reads from SQLite and returns a finished HTML page, or JSON for the API. WhiteNoise,
   which runs inside Django, serves the CSS, fonts and icons.

## Tech stack

| Layer       | Tools                                                    |
| ----------- | -------------------------------------------------------- |
| Application | Python, Django 6.1, Django REST Framework                |
| Data        | SQLite                                                   |
| Login       | Django auth, django-otp (two-step login)                 |
| Content     | Markdown (write-ups), Pillow (images)                    |
| Frontend    | Django templates and plain CSS                           |
| Hosting     | Oracle Cloud, Caddy, Gunicorn, WhiteNoise, Cloudflare DNS |
| Delivery    | GitHub Actions with a self-hosted deployment runner      |

## Where to go next

- **[Architecture](architecture.md):** the apps, the data models, and the decisions behind them
- **[Features](features.md):** what the site does, page by page
- **[Security](security.md):** login, permissions, drafts and safe Markdown
- **[API](api.md):** every endpoint, with examples
- **[Development and deployment](development.md):** run it locally, test it, and ship it

The source code is on [GitHub](https://github.com/jakembry03/krushcomics.com).
