from base64 import b32encode

import segno
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, RedirectURLMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.generic import FormView

from django_otp import login as otp_login
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_otp.util import random_hex

from . import mfa
from .forms import CodeForm, LoginCodeForm, SetupForm

SETUP_KEY_SESSION_KEY = "mfa_setup_key"


# ---------------------------------
# Logging in
# ---------------------------------

class SiteLoginView(LoginView):
    """Step one: username and password."""

    template_name = "accounts/login.html"
    next_page = "home"
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        device = mfa.get_totp_device(user)

        if device is None:
            return super().form_valid(form)

        if mfa.is_trusted_browser(self.request, user, device):
            # django-otp marks the session verified when it sees this.
            user.otp_device = device
            return super().form_valid(form)

        mfa.start_code_step(self.request, user)

        return HttpResponseRedirect(
            mfa.with_next("login_code", self.get_success_url())
        )


@method_decorator(
    [sensitive_post_parameters(), never_cache],
    name="dispatch",
)
class LoginCodeView(RedirectURLMixin, FormView):
    """Step two: a code. The user is only logged in once this passes."""

    template_name = "accounts/login_code.html"
    form_class = LoginCodeForm
    next_page = "home"

    def dispatch(self, request, *args, **kwargs):
        self.pending_user = mfa.get_pending_user(request)

        if self.pending_user is None:
            return HttpResponseRedirect(
                mfa.with_next("login", self.get_success_url())
            )

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.pending_user}

    def get_context_data(self, **kwargs):
        return super().get_context_data(next=self.get_redirect_url(), **kwargs)

    def form_valid(self, form):
        user = self.pending_user
        device = mfa.get_totp_device(user)

        del self.request.session[mfa.PENDING_SESSION_KEY]

        user.otp_device = device
        auth_login(self.request, user)

        response = HttpResponseRedirect(self.get_success_url())

        if form.cleaned_data["remember"]:
            mfa.trust_browser(response, user, device)

        return response


# ---------------------------------
# Account security
# ---------------------------------

@sensitive_post_parameters()
@never_cache
@login_required
def account(request):
    """Two-step login status, new recovery codes, and turning it off."""

    user = request.user
    enabled = mfa.get_totp_device(user) is not None
    form = None

    if enabled:
        form = CodeForm(request.POST or None, user=user)

        if request.method == "POST":
            action = request.POST.get("action")

            if action not in ("recovery", "disable"):
                return redirect("account")

            if action == "disable" and user.is_staff:
                raise PermissionDenied

            if form.is_valid():
                if action == "disable":
                    mfa.remove_mfa(user)
                    return redirect("account")

                return render(
                    request,
                    "accounts/recovery_codes.html",
                    {"codes": mfa.create_recovery_codes(user)},
                )

    context = {
        "enabled": enabled,
        "form": form,
        "recovery_count": mfa.count_recovery_codes(user),
    }

    return render(request, "accounts/account.html", context)


@method_decorator(
    [sensitive_post_parameters(), never_cache, login_required],
    name="dispatch",
)
class MfaSetupView(RedirectURLMixin, FormView):
    """Scan a QR code and confirm it, for the first app or a new one."""

    template_name = "accounts/mfa_setup.html"
    form_class = SetupForm
    next_page = "account"

    def setup(self, request, *args, **kwargs):
        super().setup(request, *args, **kwargs)

        # Not saved to the user until a code from the app confirms it.
        self.key = request.session.get(SETUP_KEY_SESSION_KEY)

    def dispatch(self, request, *args, **kwargs):
        if self.key is None:
            self.key = random_hex(20)
            request.session[SETUP_KEY_SESSION_KEY] = self.key

        self.replacing = mfa.get_totp_device(request.user) is not None

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {
            **super().get_form_kwargs(),
            "user": self.request.user,
            "key": self.key,
            "replacing": self.replacing,
        }

    def get_context_data(self, **kwargs):
        url = TOTPDevice(user=self.request.user, key=self.key).config_url
        text_key = b32encode(bytes.fromhex(self.key)).decode()

        return super().get_context_data(
            next=self.get_redirect_url(),
            replacing=self.replacing,
            # Drawn here so the secret never goes to another service.
            qr_code=segno.make(url).svg_data_uri(scale=5, light="#fff"),
            text_key=" ".join(
                text_key[i:i + 4] for i in range(0, len(text_key), 4)
            ),
            **kwargs,
        )

    def form_valid(self, form):
        device, codes = mfa.save_new_app(
            self.request.user, self.key, form.totp
        )

        del self.request.session[SETUP_KEY_SESSION_KEY]
        otp_login(self.request, device)

        return render(
            self.request,
            "accounts/recovery_codes.html",
            {"codes": codes, "continue_url": self.get_success_url()},
        )
