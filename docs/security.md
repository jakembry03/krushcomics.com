# Security

## Two-step login

Logging in can require a password and then a code from an authenticator app, such as Microsoft
Authenticator. It is required to open the admin and optional for other accounts.

```mermaid
sequenceDiagram
    actor U as User
    participant S as Site
    U->>S: Username and password
    S->>S: Correct? Remember who is logging in
    S-->>U: Ask for a code
    Note over U,S: Not logged in yet
    U->>S: Code from the app
    S->>S: Check the code and mark it used
    S-->>U: Logged in
```

A correct password alone doesn't create a logged-in session. The site only notes that this person
still owes a code, and that note expires after 10 minutes or as soon as the password changes.

**Codes** follow the TOTP standard: a new 6-digit code every 30 seconds. Checking them is left to
[django-otp](https://django-otp-official.readthedocs.io/), which:

- accepts each code only once, so a code someone else sees can't be used again
- makes each wrong guess wait longer than the last

**The QR code** used for setup is drawn by the site itself, so the secret inside it is never sent to
an outside service. It isn't saved to the account until a code proves the app has it.

**Recovery codes** cover a lost phone. There are 10, each works once, and they are shown only once.

**Remembered browsers** skip the code for 30 days, but never the password. The browser holds a signed
cookie tied to the current password and authenticator app, so changing either one makes every
remembered browser ask again.

**Changes need a code.** Replacing the app, getting new recovery codes or turning two-step login off
all need a current code, so a browser left logged in isn't enough to remove the protection.

## Admin access

The admin is open only to staff accounts that have completed two-step login. The check runs on every
admin page, not just at login:

```python
def has_permission(self, request):
    return super().has_permission(request) and request.user.is_verified()
```

Django's admin normally has its own login form, which would have been a way around the code. Here it
only redirects to the site's login page, so there is a single way in.

Hiding the `admin` link from other users is only for tidiness. The permission check is what protects
the admin.

## API access

Reading is public. Creating content needs a token whose user has the matching "add" permission, such
as `thoughts.add_post`.

Being staff is deliberately not enough. A script or service can have its own account that can create
posts and do nothing else, so a leaked token does limited damage.

Tokens don't use two-step login, since a script can't type a code. That makes narrow permissions
more important.

## Draft write-ups

A write-up is hidden until it is marked as published. Public pages use one shared query,
`WriteUp.objects.published()`. Staff can preview a draft at its normal address, and everyone else
gets a "not found" page, which doesn't reveal that the draft exists.

## Safe Markdown

Write-ups are written in Markdown, which normally allows raw HTML and therefore scripts. The site's
filter closes that off in two ways:

- raw HTML is shown as text instead of being run
- links and images must start with `http://`, `https://`, `mailto:`, `/` or `#`, which blocks
  addresses such as `javascript:`

Only trusted people can write content today. The filter means a stolen account or a careless paste
still can't put a script on a page.

## Redirects

After logging in, people return to the page they came from. That address is only followed if it is on
this site. Otherwise, a crafted login link could send someone to a fake copy of it.

## Connections and secrets

- All traffic uses HTTPS. In production, session and CSRF cookies are only sent over HTTPS.
- Secrets come from environment variables and are never in the repository. The application won't
  start without its secret key.
- Debug mode is off unless it is explicitly turned on.

## Known limits

- Authenticator secrets and recovery codes are stored in the database without extra encryption, so
  the database and its backups have to be kept private.
- Someone who loses both their phone and their recovery codes needs
  [a reset on the server](development.md#useful-commands).
