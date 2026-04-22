from django.apps import AppConfig


class EventsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'events'
    
    def ready(self):
        """Ensure basic user groups exist: 'Alumni' and 'Others'.

        This runs on app startup and is safe when migrations haven't run yet
        (we catch DB/operational errors).
        """
        try:
            # Import here to avoid app registry issues at import time
            from django.contrib.auth.models import Group
            from django.db import ProgrammingError, OperationalError
            import logging
            logger = logging.getLogger(__name__)

            for group_name in ("Alumni", "Others"):
                Group.objects.get_or_create(name=group_name)
        except (ProgrammingError, OperationalError) as e:
            # Database tables may not be created yet (during migrate); ignore
            try:
                logger.debug("Groups not created yet (DB not ready): %s", e)
            except Exception:
                pass
        except Exception as exc:
            try:
                logger.exception("Unexpected error while ensuring groups: %s", exc)
            except Exception:
                pass
