# Architecture

## Apps

The project is split into Django apps by content type. Each owns its models, pages, admin setup,
tests and, where it has one, its part of the API.

| App           | Responsible for                                                              |
| ------------- | ---------------------------------------------------------------------------- |
| `core`        | Home and about pages, the base template, shared styles, the API token check  |
| `accounts`    | Login, two-step login, the account page, the custom admin site               |
| `thoughts`    | Reviews and posts                                                            |
| `projects`    | Development projects                                                         |
| `security`    | CTF events and write-ups                                                     |
| `krushcomics` | Settings and the top-level URL configuration                                 |

Inside a content app, the same kind of code always lives in the same place:

- `models.py`: database tables
- `services.py`: helpers for the latest items shown on the hub pages and the home page
- `views.py`: HTML pages
- `api.py`: JSON endpoints (`thoughts` and `projects`)

## Data model

```mermaid
erDiagram
    CTF ||--o{ WriteUp : "has"
    CTF {
        string name
        int year
        string slug UK
    }
    WriteUp {
        string title
        string slug
        string category
        string difficulty
        text body
        bool is_published
        datetime published_at
    }
    Review {
        string title
        decimal rating
        text body
        datetime created_at
    }
    Post {
        string title
        text body
        datetime created_at
    }
    Project {
        string title
        text description
        string github_url
        datetime created_at
    }
```

Only the main fields are shown. `core` also has `SiteProfile` and `AboutSitePage`, which hold the
text for the home and about pages so it can be edited in the admin.

A CTF can't be deleted while it still has write-ups, so removing an event never silently removes
the work attached to it.

## Design decisions

### Two models, one feed

Reviews and posts appear together as "thoughts", but they are separate tables because only reviews
have a rating. Each model carries a plain `kind` attribute (`"review"` or `"post"`), which templates
and the API use to tell them apart:

```python
class Review(models.Model):
    # Plain class attribute, not a database field.
    kind = "review"
```

A helper called `newest_first()` fetches both and sorts them together in Python.

**Trade-off:** the combined archive loads every matching row before splitting it into pages. That is
simple and works well at this size. With many thousands of entries, a database-level union would be
the better choice.

The Security section uses the same pattern, so future Labs and Research entries can join its feed by
providing `kind`, `published_at` and `get_absolute_url()`.

### Moving models without moving data

Reviews and posts used to live in two separate apps. When they were merged into `thoughts`, the
models kept their original table names:

```python
class Meta:
    db_table = "reviews_review"
```

No table was renamed or copied, so existing rows were never at risk. A second migration updated
Django's content types, which kept permissions and admin history working.

### SQLite

SQLite is a single file with no separate server to run, secure or upgrade. That suits a site on one
machine with one main author and far more reads than writes.

**Trade-off:** it allows one write at a time and ties the data to one server. Because all queries go
through Django's ORM, moving to PostgreSQL later would mostly be a settings change and a data
transfer.

### Server-rendered pages

Pages are Django templates with plain CSS. Content sites don't need much interactivity, and this
leaves nothing to compile and no frontend dependencies to keep updated.

Shared components and color tokens live in one stylesheet, `site.css`. Each app's stylesheet only
adds what is unique to it. The site and the admin share one navbar template, so the link list is
only edited in one place.

### A small, explicit API

Each URL is one class, with one method per HTTP verb. Input is checked by hand and responses are
built as plain dictionaries, without serializers or generated views.

**Trade-off:** this repeats a little code, but with only a few endpoints, everything one does can be
read in one place.

### Static files

WhiteNoise serves CSS, fonts and icons from inside the application, compressed and with a content
hash in each filename. Browsers can cache them indefinitely, because a changed file gets a new name.
