from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from rest_framework.authtoken.models import Token


class ApiAuthenticationTests(TestCase):

    def setUp(self):
        """
        Create a temporary test user and API token before each test.
        """

        User = get_user_model()

        self.user = User.objects.create_user(
            username="api-test-user",
            password="test-password-123",
        )

        self.token = Token.objects.create(
            user=self.user,
        )


    def test_auth_check_requires_token(self):
        """
        Requests without authentication should be rejected.
        """

        response = self.client.get(
            reverse("api_auth_check")
        )

        self.assertEqual(
            response.status_code,
            401,
        )


    def test_auth_check_accepts_valid_token(self):
        """
        A valid API token should authenticate the associated user.
        """

        response = self.client.get(
            reverse("api_auth_check"),
            HTTP_AUTHORIZATION=f"Token {self.token.key}",
        )

        self.assertEqual(
            response.status_code,
            200,
        )

        data = response.json()

        self.assertEqual(
            data["authenticated"],
            True,
        )

        self.assertEqual(
            data["user_id"],
            self.user.pk,
        )

        self.assertEqual(
            data["username"],
            "api-test-user",
        )


    def test_auth_check_rejects_invalid_token(self):
        """
        An invalid API token should be rejected.
        """

        response = self.client.get(
            reverse("api_auth_check"),
            HTTP_AUTHORIZATION="Token definitely-not-a-valid-token",
        )

        self.assertEqual(
            response.status_code,
            401,
        )


# CompressedManifestStaticFilesStorage needs `collectstatic` to have run,
# which CI does not do, so use plain static storage for these tests.
@override_settings(
    STORAGES={
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    },
)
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

        self.assertRedirects(response, "/admin/login/?next=/admin/")
