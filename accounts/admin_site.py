from django.contrib.admin import AdminSite
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.urls import reverse

from .mfa import get_totp_device, start_code_step, with_next


class KrushAdminSite(AdminSite):
    """The Django admin, open only to staff who passed the two-step login."""

    def has_permission(self, request):
        return super().has_permission(request) and request.user.is_verified()

    def login(self, request, extra_context=None):
        """
        Never log anyone in here: send them to whichever site page gets
        them closer to the admin, so the code step can't be skipped.
        """

        target = LoginView().get_redirect_url(request) or reverse("admin:index")

        if self.has_permission(request):
            return HttpResponseRedirect(target)

        if not request.user.is_authenticated:
            return HttpResponseRedirect(with_next("login", target))

        if not super().has_permission(request):
            raise PermissionDenied

        if get_totp_device(request.user) is None:
            return HttpResponseRedirect(with_next("mfa_setup", target))

        # Logged in before two-step login was set up, or the app was replaced.
        start_code_step(request, request.user)
        return HttpResponseRedirect(with_next("login_code", target))
