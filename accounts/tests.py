import time
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.oath import TOTP
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework.authtoken.models import Token

from . import mfa
from .views import SETUP_KEY_SESSION_KEY


def app_code(key, step=0):
    """The code an authenticator app shows `step` time steps from now."""

    totp = TOTP(bytes.fromhex(key))
    totp.time = time.time() + step * 30

    return f"{totp.token():06d}"


def create_device(user):
    """Give the user an app and recovery codes. Return (device, codes)."""

    device = TOTPDevice.objects.create(user=user)

    return device, mfa.create_recovery_codes(user)


def verify_session(client, device):
    session = client.session
    session[DEVICE_ID_SESSION_KEY] = device.persistent_id
    session.save()


# CompressedManifestStaticFilesStorage needs `collectstatic` to have run,
# which CI does not do, so use plain static storage for these tests. The fast
# password hasher only saves time.
page_settings = override_settings(
    STORAGES={
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    },
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)


@page_settings
class LoginTests(TestCase):

    PASSWORD = "test-password-123"

    def setUp(self):
        User = get_user_model()

        self.regular_user = User.objects.create_user(
            username="regular",
            password=self.PASSWORD,
        )
        self.staff_user = User.objects.create_user(
            username="staff",
            password=self.PASSWORD,
            is_staff=True,
        )

    def log_in(self, username="regular", password=PASSWORD, **extra):
        return self.client.post(
            reverse("login"),
            {"username": username, "password": password, **extra},
        )

    def assert_navbar(self, url, *, login, logout, admin):
        response = self.client.get(url)

        for shown, markup in (
            (login, f'href="{reverse("login")}'),
            (logout, f'action="{reverse("logout")}"'),
            (admin, f'href="{reverse("admin:index")}"'),
        ):
            if shown:
                self.assertContains(response, markup)
            else:
                self.assertNotContains(response, markup)

    def test_navbar_when_logged_out(self):
        self.assert_navbar(
            reverse("home"), login=True, logout=False, admin=False
        )

    def test_navbar_for_regular_user(self):
        self.client.force_login(self.regular_user)
        self.assert_navbar(
            reverse("home"), login=False, logout=True, admin=False
        )

    def test_navbar_for_staff_user(self):
        self.client.force_login(self.staff_user)
        self.assert_navbar(
            reverse("home"), login=False, logout=True, admin=True
        )

    def test_navbar_inside_admin(self):
        self.client.force_login(self.staff_user)
        verify_session(self.client, create_device(self.staff_user)[0])
        self.assert_navbar(
            reverse("admin:index"), login=False, logout=True, admin=True
        )

    def test_login_link_returns_to_current_page(self):
        response = self.client.get("/thoughts/archive/all/?q=a&page=2")

        self.assertContains(
            response,
            "/login/?next=%2Fthoughts%2Farchive%2Fall%2F%3Fq%3Da%26page%3D2",
        )

    def test_login_goes_home_by_default(self):
        response = self.log_in()

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(
            self.client.session["_auth_user_id"], str(self.regular_user.pk)
        )

    def test_login_follows_local_next(self):
        response = self.log_in(next=reverse("projects"))

        self.assertRedirects(response, reverse("projects"))

    def test_login_ignores_external_next(self):
        response = self.log_in(next="https://evil.example/")

        self.assertRedirects(response, reverse("home"))

    def test_wrong_password_shows_error(self):
        response = self.log_in(password="wrong")

        self.assertContains(response, "Please enter a correct username")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_page_redirects_logged_in_user(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(reverse("login"))

        self.assertRedirects(response, reverse("home"))

    def test_logout(self):
        self.client.force_login(self.regular_user)

        response = self.client.post(reverse("logout"))

        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_rejects_get(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(reverse("logout"))

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_regular_user_cannot_open_admin(self):
        self.client.force_login(self.regular_user)

        response = self.client.get(reverse("admin:index"))

        self.assertRedirects(
            response, "/admin/login/?next=/admin/", target_status_code=403
        )


@page_settings
class TwoStepTestCase(TestCase):

    PASSWORD = "test-password-123"

    def setUp(self):
        User = get_user_model()

        self.user = User.objects.create_user("regular", password=self.PASSWORD)
        self.staff = User.objects.create_user(
            "staff", password=self.PASSWORD, is_staff=True
        )

    def enter_password(self, user, password=PASSWORD, **extra):
        return self.client.post(
            reverse("login"),
            {"username": user.username, "password": password, **extra},
        )

    def enter_code(self, code, **extra):
        return self.client.post(reverse("login_code"), {"code": code, **extra})

    def assert_logged_in(self, expected):
        self.assertEqual("_auth_user_id" in self.client.session, expected)

    def assert_admin_open(self, expected):
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 200 if expected else 302)


class LoginCodeTests(TwoStepTestCase):

    def setUp(self):
        super().setUp()
        self.device, self.codes = create_device(self.staff)

    def test_password_alone_does_not_log_in(self):
        response = self.enter_password(self.staff, next="/projects/")

        self.assertRedirects(response, "/login/code/?next=%2Fprojects%2F")
        self.assert_logged_in(False)
        self.assert_admin_open(False)

    def test_code_finishes_login(self):
        self.enter_password(self.staff)
        response = self.enter_code(app_code(self.device.key), next="/projects/")

        self.assertRedirects(response, "/projects/")
        self.assert_admin_open(True)

    def test_external_next_is_ignored(self):
        self.enter_password(self.staff)
        response = self.enter_code(
            app_code(self.device.key), next="https://evil.example/"
        )

        self.assertRedirects(response, reverse("home"))

    def test_wrong_code(self):
        self.enter_password(self.staff)
        wrong = f"{(int(app_code(self.device.key)) + 1) % 10**6:06d}"
        response = self.enter_code(wrong)

        self.assertContains(response, "That code didn&#x27;t work")
        self.assert_logged_in(False)

    def test_guessing_is_slowed_down(self):
        self.enter_password(self.staff)
        self.enter_code("abcdef")
        response = self.enter_code(app_code(self.device.key))

        self.assertContains(response, "Too many wrong codes")
        self.assert_logged_in(False)

    def test_code_cannot_be_reused(self):
        code = app_code(self.device.key)
        self.enter_password(self.staff)
        self.enter_code(code)
        self.client.post(reverse("logout"))

        self.enter_password(self.staff)
        self.enter_code(code)

        self.assert_logged_in(False)

    def test_recovery_code_works_once(self):
        for expected in (True, False):
            self.enter_password(self.staff)
            self.enter_code(self.codes[0].upper())
            self.assert_logged_in(expected)
            self.client.post(reverse("logout"))

        self.assertEqual(mfa.count_recovery_codes(self.staff), 9)

    def test_another_users_code_is_rejected(self):
        other_device, other_codes = create_device(self.user)

        self.enter_password(self.staff)
        self.enter_code(other_codes[0])

        self.assert_logged_in(False)
        self.assertEqual(mfa.count_recovery_codes(self.user), 10)

    def test_code_page_needs_a_password_first(self):
        response = self.client.get(reverse("login_code"))

        self.assertRedirects(response, "/login/?next=%2F")

    def test_code_step_expires(self):
        self.enter_password(self.staff)
        session = self.client.session
        pending = session[mfa.PENDING_SESSION_KEY]
        pending["started"] -= mfa.PENDING_MAX_AGE + 1
        session[mfa.PENDING_SESSION_KEY] = pending
        session.save()

        self.enter_code(app_code(self.device.key))

        self.assert_logged_in(False)

    def test_password_change_cancels_code_step(self):
        self.enter_password(self.staff)
        self.staff.set_password("something-else-456")
        self.staff.save()

        self.enter_code(app_code(self.device.key))

        self.assert_logged_in(False)


class RememberBrowserTests(TwoStepTestCase):

    def setUp(self):
        super().setUp()
        self.device, _ = create_device(self.staff)

    def log_in_and_out(self, **extra):
        self.enter_password(self.staff)
        self.enter_code(app_code(self.device.key), **extra)
        self.client.post(reverse("logout"))

    def test_remembered_browser_skips_code(self):
        self.log_in_and_out(remember="on")
        self.enter_password(self.staff)

        self.assert_admin_open(True)

    def test_remembered_browser_still_needs_password(self):
        self.log_in_and_out(remember="on")
        self.enter_password(self.staff, password="wrong")

        self.assert_logged_in(False)

    def test_not_remembered_by_default(self):
        self.log_in_and_out()
        self.enter_password(self.staff)

        self.assert_logged_in(False)

    def test_does_not_cover_another_user(self):
        create_device(self.user)
        self.log_in_and_out(remember="on")
        self.enter_password(self.user)

        self.assert_logged_in(False)

    def test_forged_cookie_is_ignored(self):
        self.client.cookies[mfa.TRUSTED_COOKIE] = f"{self.staff.pk}:forged"
        self.enter_password(self.staff)

        self.assert_logged_in(False)

    def test_password_change_forgets_browser(self):
        self.log_in_and_out(remember="on")
        self.staff.set_password("something-else-456")
        self.staff.save()
        self.enter_password(self.staff, password="something-else-456")

        self.assert_logged_in(False)

    def test_new_app_forgets_browser(self):
        self.log_in_and_out(remember="on")
        self.device.delete()
        create_device(self.staff)
        self.enter_password(self.staff)

        self.assert_logged_in(False)


class AdminTwoStepTests(TwoStepTestCase):

    def test_admin_login_page_sends_visitors_to_site_login(self):
        for method in (self.client.get, self.client.post):
            response = method(
                "/admin/login/?next=/admin/auth/user/",
                {"username": "staff", "password": self.PASSWORD}
                if method == self.client.post else None,
            )

            self.assertRedirects(response, "/login/?next=%2Fadmin%2Fauth%2Fuser%2F")
            self.assert_logged_in(False)

    def test_staff_without_app_must_set_it_up(self):
        response = self.enter_password(self.staff, next="/admin/")
        response = self.client.get("/admin/", follow=True)

        self.assertRedirects(response, "/account/two-step/?next=%2Fadmin%2F")

    def test_older_session_must_enter_code(self):
        self.client.force_login(self.staff)
        device, _ = create_device(self.staff)

        response = self.client.get("/admin/", follow=True)
        self.assertRedirects(response, "/login/code/?next=%2Fadmin%2F")

        response = self.enter_code(app_code(device.key), next="/admin/")
        self.assertRedirects(response, "/admin/")

    def test_api_token_needs_no_code(self):
        create_device(self.staff)
        token = Token.objects.create(user=self.staff)

        response = self.client.get(
            reverse("api_auth_check"),
            HTTP_AUTHORIZATION=f"Token {token.key}",
        )

        self.assertEqual(response.status_code, 200)

    def test_device_pages_hide_secrets(self):
        self.staff.is_superuser = True
        self.staff.save()
        device, codes = create_device(self.staff)
        self.client.force_login(self.staff)
        verify_session(self.client, device)
        static = self.staff.staticdevice_set.get()

        for url in (
            reverse("admin:otp_totp_totpdevice_change", args=[device.pk]),
            reverse("admin:otp_static_staticdevice_change", args=[static.pk]),
        ):
            response = self.client.get(url)

            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, device.key)
            self.assertNotContains(response, codes[0].replace("-", ""))


class SetupTests(TwoStepTestCase):

    url = "/account/two-step/"

    def start(self, user):
        self.client.force_login(user)
        response = self.client.get(self.url)

        return response, self.client.session[SETUP_KEY_SESSION_KEY]

    def test_needs_login(self):
        for url in (self.url, "/account/"):
            self.assertRedirects(self.client.get(url), f"/login/?next={url}")

    def test_setup_opens_admin_and_shows_codes(self):
        response, key = self.start(self.staff)
        self.assertContains(response, "data:image/svg+xml")

        response = self.client.post(
            self.url, {"new_code": app_code(key), "next": "/admin/"}
        )

        self.assertEqual(len(response.context["codes"]), 10)
        self.assertContains(response, 'href="/admin/"')
        self.assert_admin_open(True)

    def test_wrong_code_saves_nothing(self):
        _, key = self.start(self.user)
        self.client.post(self.url, {"new_code": "abcdef"})

        self.assertIsNone(mfa.get_totp_device(self.user))
        # The QR code already scanned still works.
        self.assertEqual(self.client.session[SETUP_KEY_SESSION_KEY], key)

    def test_replacing_needs_current_code(self):
        old, codes = create_device(self.user)
        _, key = self.start(self.user)

        self.client.post(self.url, {"new_code": app_code(key)})
        self.client.post(
            self.url, {"new_code": app_code(key), "current_code": "wrong"}
        )
        self.assertEqual(mfa.get_totp_device(self.user), old)

        self.client.post(
            self.url,
            {"new_code": app_code(key), "current_code": app_code(old.key)},
        )
        self.assertEqual(mfa.get_totp_device(self.user).key, key)
        self.assertEqual(TOTPDevice.objects.filter(user=self.user).count(), 1)


class AccountTests(TwoStepTestCase):

    def submit(self, user, action, code=None):
        device, codes = create_device(user)
        self.client.force_login(user)

        return codes, self.client.post(
            reverse("account"),
            {"action": action, "code": code or app_code(device.key)},
        )

    def test_page_when_off(self):
        self.client.force_login(self.user)

        self.assertContains(
            self.client.get(reverse("account")), "Set up two-step login"
        )

    def test_turn_off(self):
        self.submit(self.user, "disable")

        self.assertIsNone(mfa.get_totp_device(self.user))
        self.assertEqual(mfa.count_recovery_codes(self.user), 0)

    def test_turn_off_needs_right_code(self):
        self.submit(self.user, "disable", code="wrong")

        self.assertIsNotNone(mfa.get_totp_device(self.user))

    def test_staff_cannot_turn_off(self):
        _, response = self.submit(self.staff, "disable")

        self.assertEqual(response.status_code, 403)
        self.assertIsNotNone(mfa.get_totp_device(self.staff))

    def test_new_recovery_codes_replace_old(self):
        old, response = self.submit(self.user, "recovery")

        self.assertEqual(len(response.context["codes"]), 10)
        self.assertFalse(set(old) & set(response.context["codes"]))
        self.assertEqual(mfa.count_recovery_codes(self.user), 10)


class ResetCommandTests(TwoStepTestCase):

    def test_reset(self):
        create_device(self.staff)
        call_command("reset_mfa", "staff", stdout=StringIO())

        self.assertIsNone(mfa.get_totp_device(self.staff))
        self.assertEqual(mfa.count_recovery_codes(self.staff), 0)

    def test_unknown_user(self):
        with self.assertRaises(CommandError):
            call_command("reset_mfa", "nobody")
