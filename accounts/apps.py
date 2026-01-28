from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        # Wire social account signals to keep google_id/avatar in sync.
        from . import signals  # noqa: F401
