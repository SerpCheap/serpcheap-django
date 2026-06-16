from django.apps import AppConfig


class SerpCheapConfig(AppConfig):
    name = "serpcheap_django"
    verbose_name = "serp.cheap"

    def ready(self):
        from django.core.signals import setting_changed

        from .client import reset_client

        setting_changed.connect(reset_client, dispatch_uid="serpcheap_django.reset_client")
