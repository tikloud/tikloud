"""Public operational endpoints used by container and load-balancer probes."""

import logging

from django.db import connection
from django.http import HttpRequest, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
@never_cache
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness probe: the process is running and can answer HTTP requests."""
    return JsonResponse({"status": "ok"})


@require_GET
@never_cache
def readyz(request: HttpRequest) -> JsonResponse:
    """Readiness probe: the process can reach the database."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.warning("Readiness check failed: database is not reachable", exc_info=True)
        return JsonResponse({"status": "unavailable", "database": "error"}, status=503)

    return JsonResponse({"status": "ok", "database": "ok"})
