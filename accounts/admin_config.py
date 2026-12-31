from django.contrib.admin.apps import AdminConfig


# Kept out of apps.py so Django still auto-detects AccountsConfig there.
class KrushAdminConfig(AdminConfig):
    default_site = "accounts.admin_site.KrushAdminSite"
