# API

A small JSON API for reading thoughts and projects, and for creating them from scripts and other
services.

**Base URL:** `https://krushcomics.com/api/v1/`

## Endpoints

| Method | Path                      | Access                 | Description                         |
| ------ | ------------------------- | ---------------------- | ----------------------------------- |
| GET    | `auth/check/`             | Any valid token        | Who a token belongs to              |
| GET    | `thoughts/`               | Public                 | Reviews and posts together          |
| GET    | `thoughts/posts/`         | Public                 | All posts                           |
| POST   | `thoughts/posts/`         | `thoughts.add_post`    | [Create a post](#create-a-post)     |
| GET    | `thoughts/posts/<id>/`    | Public                 | One post                            |
| GET    | `thoughts/reviews/`       | Public                 | All reviews                         |
| POST   | `thoughts/reviews/`       | `thoughts.add_review`  | [Create a review](#create-a-review) |
| GET    | `thoughts/reviews/<id>/`  | Public                 | One review                          |
| GET    | `projects/`               | Public                 | All projects                        |
| POST   | `projects/`               | `projects.add_project` | [Create a project](#create-a-project) |
| GET    | `projects/<id>/`          | Public                 | One project                         |

Lists are newest first and return everything at once, without pages. Posts and reviews are numbered
separately, so post 1 and review 1 are different things.

## Authentication

Send a token in the `Authorization` header:

```http
Authorization: Token <your-token>
```

A site administrator creates tokens and gives the account the permissions listed above. To check a
token:

```bash
curl https://krushcomics.com/api/v1/auth/check/ \
  -H "Authorization: Token <your-token>"
```

```json
{
  "authenticated": true,
  "user_id": 7,
  "username": "example-bot",
  "is_staff": false,
  "is_superuser": false
}
```

!!! note

    An invalid token is rejected everywhere, including on public endpoints. To read public data,
    leave the header out.

## Reading

```bash
curl https://krushcomics.com/api/v1/thoughts/
```

```json
{
  "count": 2,
  "results": [
    {
      "id": 1,
      "type": "review",
      "title": "Example review",
      "created_at": "2026-12-30T18:00:00+00:00",
      "rating": 8.5
    },
    {
      "id": 1,
      "type": "post",
      "title": "Example post",
      "created_at": "2026-12-29T18:00:00+00:00"
    }
  ]
}
```

Only reviews have a `rating`. The body text isn't included in responses.

A project looks like this:

```json
{
  "id": 1,
  "title": "Example project",
  "description": "What it does.",
  "github_url": "https://github.com/example/project"
}
```

## Creating

Successful requests return `201` and the new object.

### Create a post

| Field   | Rules                             |
| ------- | --------------------------------- |
| `title` | Required, up to 200 characters    |
| `body`  | Required                          |

```bash
curl -X POST https://krushcomics.com/api/v1/thoughts/posts/ \
  -H "Authorization: Token <your-token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Hello", "body": "First post from the API."}'
```

### Create a review

| Field    | Rules                                            |
| -------- | ------------------------------------------------ |
| `title`  | Required, up to 200 characters                   |
| `body`   | Required                                         |
| `rating` | Required, 0 to 10, at most one decimal place     |

```json
{"title": "Example review", "body": "Worth watching.", "rating": 8.5}
```

### Create a project

| Field         | Rules                                                  |
| ------------- | ------------------------------------------------------ |
| `title`       | Required, up to 200 characters                         |
| `description` | Required                                               |
| `github_url`  | Required, an `https://github.com/...` address          |

```json
{"title": "Example project", "description": "What it does.", "github_url": "https://github.com/example/project"}
```

## Errors

| Status | Meaning                                         | Body                                  |
| ------ | ----------------------------------------------- | ------------------------------------- |
| `400`  | A field is missing or invalid                   | `{"errors": {"<field>": "<message>"}}` |
| `401`  | The token is missing or invalid                 | `{"detail": "<message>"}`             |
| `403`  | The token's user lacks the needed permission    | `{"detail": "<message>"}`             |
| `404`  | No object has that ID                           | `{"error": "<message>"}`              |
| `405`  | The endpoint doesn't support that method        | `{"detail": "<message>"}`             |

All field problems are reported together, so a request can be fixed in one go:

```json
{
  "errors": {
    "body": "Body is required and must be text.",
    "rating": "Rating must be between 0 and 10."
  }
}
```
