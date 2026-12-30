from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name="home"),
    path("about/", views.about, name="about"),
    path("about-this-site/", views.about_site, name="about_site"),

    # next_page is set here rather than with LOGIN_REDIRECT_URL and
    # LOGOUT_REDIRECT_URL, which would also change the admin's own logout.
    path(
        "login/",
        LoginView.as_view(
            template_name="core/login.html",
            next_page="home",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", LogoutView.as_view(next_page="home"), name="logout"),
]