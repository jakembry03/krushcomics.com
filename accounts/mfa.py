"""
Two-step login helpers, built on django-otp.

Each user has at most one authenticator app (TOTPDevice) and one set of
recovery codes (StaticDevice). A session counts as verified when django-otp
has the user's TOTPDevice stored in it (`request.user.is_verified()`).
"""

import math
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.http import urlencode

from django_otp import verify_token
from django_otp.oath import TOTP
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

RECOVERY_CODE_COUNT = 10

# The user who entered a correct password and still owes a code.
PENDING_SESSION_KEY = "mfa_pending"
PENDING_MAX_AGE = 10 * 60

TRUSTED_COOKIE = "mfa_trusted"
TRUSTED_MAX_AGE = 30 * 24 * 60 * 60

INVALID_CODE = (
    "That code didn't work. Each code can only be used once, so wait for "
    "your app to show a new one and try again."
)


def with_next(url_name, target):
    return f"{reverse(url_name)}?{urlencode({'next': target})}"


def get_totp_device(user):
    """Return the user's authenticator app, or None if it isn't set up."""

    return TOTPDevice.objects.filter(user=user, confirmed=True).first()


# ---------------------------------
# Checking codes
# ---------------------------------

def check_code(user, code):
    """
    Check an app code or recovery code, using it up if it is correct.
    Return None on success, or an error message.
    """

    code = code.replace(" ", "").replace("-", "").lower()

    if len(code) == 6:
        device = get_totp_device(user)
    else:
        device = StaticDevice.objects.filter(user=user, confirmed=True).first()

    if device is None:
        return INVALID_CODE

    allowed, details = device.verify_is_allowed()

    if not allowed:
        wait = (details["locked_until"] - timezone.now()).total_seconds()
        return f"Too many wrong codes. Try again in {max(1, math.ceil(wait))} seconds."

    if verify_token(user, device.persistent_id, code) is None:
        return INVALID_CODE

    return None


# ---------------------------------
# Between the password and the code
# ---------------------------------

def start_code_step(request, user):
    """Remember that this user's password was correct. Does not log in."""

    request.session[PENDING_SESSION_KEY] = {
        "user_id": user.pk,
        # Changes with the password, so a password change cancels the login.
        "auth_hash": user.get_session_auth_hash(),
        "started": time.time(),
    }


def get_pending_user(request):
    pending = request.session.get(PENDING_SESSION_KEY)

    if not pending or time.time() - pending["started"] > PENDING_MAX_AGE:
        return None

    user = get_user_model().objects.filter(
        pk=pending["user_id"],
        is_active=True,
    ).first()

    if user is None or not constant_time_compare(
        pending["auth_hash"], user.get_session_auth_hash()
    ):
        return None

    return user


# ---------------------------------
# Remembered browsers
# ---------------------------------

def _trusted_value(user, device):
    # Built from the password hash and app key, so changing either one
    # makes every remembered browser ask for a code again.
    digest = salted_hmac(
        "accounts.mfa.trusted",
        f"{user.pk}:{user.password}:{device.key}",
        algorithm="sha256",
    ).hexdigest()

    return f"{user.pk}:{digest}"


def trust_browser(response, user, device):
    response.set_signed_cookie(
        TRUSTED_COOKIE,
        _trusted_value(user, device),
        salt=TRUSTED_COOKIE,
        max_age=TRUSTED_MAX_AGE,
        path=reverse("login"),
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
    )


def is_trusted_browser(request, user, device):
    value = request.get_signed_cookie(
        TRUSTED_COOKIE,
        default="",
        salt=TRUSTED_COOKIE,
        max_age=TRUSTED_MAX_AGE,
    )

    return constant_time_compare(value, _trusted_value(user, device))


# ---------------------------------
# Setup, recovery codes and reset
# ---------------------------------

def match_new_app(key, code):
    """
    Check a code against a key that isn't saved yet. Return the matching
    TOTP state, or None.
    """

    code = code.replace(" ", "")

    if len(code) != 6 or not (code.isascii() and code.isdigit()):
        return None

    totp = TOTP(bytes.fromhex(key))
    totp.time = time.time()

    return totp if totp.verify(int(code), tolerance=1) else None


@transaction.atomic
def save_new_app(user, key, totp):
    """Replace the user's app and recovery codes. Return (device, codes)."""

    TOTPDevice.objects.filter(user=user).delete()

    device = TOTPDevice.objects.create(
        user=user,
        name="Authenticator app",
        key=key,
        drift=totp.drift,
        # The setup code counts as used.
        last_t=totp.t(),
    )

    return device, create_recovery_codes(user)


@transaction.atomic
def create_recovery_codes(user):
    StaticDevice.objects.filter(user=user).delete()

    device = StaticDevice.objects.create(user=user, name="Recovery codes")
    codes = [StaticToken.random_token() for _ in range(RECOVERY_CODE_COUNT)]
    StaticToken.objects.bulk_create(
        StaticToken(device=device, token=code) for code in codes
    )

    return [f"{code[:4]}-{code[4:]}" for code in codes]


def count_recovery_codes(user):
    return StaticToken.objects.filter(device__user=user).count()


@transaction.atomic
def remove_mfa(user):
    TOTPDevice.objects.filter(user=user).delete()
    StaticDevice.objects.filter(user=user).delete()
