from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.SiteLoginView.as_view(), name="login"),
    path("login/code/", views.LoginCodeView.as_view(), name="login_code"),

    # next_page is set here rather than with LOGOUT_REDIRECT_URL, which
    # would also change the admin's own logout.
    path("logout/", LogoutView.as_view(next_page="home"), name="logout"),

    path("account/", views.account, name="account"),
    path("account/two-step/", views.MfaSetupView.as_view(), name="mfa_setup"),
]
