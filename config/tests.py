import json
import logging
from typing import Any, cast

from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse

from config.log_filters import JsonFormatter, RequestIDFilter
from config.middleware import REQUEST_ID_HEADER, RequestIDMiddleware, _request_id
from config.urls import handler403, handler404, handler500


class ErrorPageTests(TestCase):
    def test_404_renders_custom_template(self) -> None:
        response = self.client.get("/this-page-does-not-exist")

        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)


class ErrorHandlerTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()

    def test_handler403_renders_template(self) -> None:
        response = handler403(self.factory.get("/"), PermissionDenied())

        self.assertEqual(response.status_code, 403)
        self.assertIn(b"Access denied", response.content)

    def test_handler404_renders_template(self) -> None:
        response = handler404(self.factory.get("/"), Exception("missing"))

        self.assertEqual(response.status_code, 404)
        self.assertIn(b"Page not found", response.content)

    def test_handler500_renders_template(self) -> None:
        response = handler500(self.factory.get("/"))

        self.assertEqual(response.status_code, 500)
        self.assertIn(b"Something went wrong", response.content)


class InternationalizationSettingsTests(TestCase):
    def test_core_i18n_settings(self) -> None:
        self.assertEqual(settings.LANGUAGE_CODE, "en")
        self.assertIn("en", [code for code, _name in settings.LANGUAGES])
        self.assertIn(settings.BASE_DIR / "locale", settings.LOCALE_PATHS)
        self.assertEqual(settings.LANGUAGE_COOKIE_NAME, "tikloud-language")

    def test_locale_middleware_is_between_session_and_common(self) -> None:
        middleware = list(settings.MIDDLEWARE)
        session = middleware.index("django.contrib.sessions.middleware.SessionMiddleware")
        locale = middleware.index("django.middleware.locale.LocaleMiddleware")
        common = middleware.index("django.middleware.common.CommonMiddleware")

        self.assertLess(session, locale)
        self.assertLess(locale, common)

    def test_i18n_context_processor_is_enabled(self) -> None:
        templates = cast(list[dict[str, Any]], settings.TEMPLATES)
        processors = templates[0]["OPTIONS"]["context_processors"]

        self.assertIn("django.template.context_processors.i18n", processors)


class RequestIDMiddlewareTests(TestCase):
    def _middleware(self) -> RequestIDMiddleware:
        return RequestIDMiddleware(lambda request: HttpResponse("ok"))

    def test_uses_incoming_request_id(self) -> None:
        response = self._middleware()(
            RequestFactory().get("/", HTTP_X_REQUEST_ID="caller-supplied-id")
        )

        self.assertEqual(response[REQUEST_ID_HEADER], "caller-supplied-id")

    def test_generates_request_id_when_missing(self) -> None:
        response = self._middleware()(RequestFactory().get("/"))

        request_id = response[REQUEST_ID_HEADER]
        self.assertTrue(request_id)
        self.assertEqual(len(request_id), 32)

    def test_response_contains_request_id_header(self) -> None:
        response = self.client.get(reverse("pages:home"))

        self.assertIn(REQUEST_ID_HEADER, response)


class LoggingTests(TestCase):
    def _record(self) -> logging.LogRecord:
        return logging.LogRecord(
            name="tests.logging",
            level=logging.WARNING,
            pathname=__file__,
            lineno=1,
            msg="something happened",
            args=(),
            exc_info=None,
        )

    def test_request_id_filter_injects_current_request_id(self) -> None:
        record = self._record()
        token = _request_id.set("request-from-context")
        try:
            RequestIDFilter().filter(record)
        finally:
            _request_id.reset(token)

        self.assertEqual(record.__dict__["request_id"], "request-from-context")

    def test_request_id_filter_defaults_to_dash(self) -> None:
        record = self._record()

        RequestIDFilter().filter(record)

        self.assertEqual(record.__dict__["request_id"], "-")

    def test_json_formatter_output_is_valid_json_with_request_id(self) -> None:
        record = self._record()
        record.__dict__["request_id"] = "json-request-id"

        payload = json.loads(JsonFormatter().format(record))

        self.assertEqual(payload["level"], "WARNING")
        self.assertEqual(payload["logger"], "tests.logging")
        self.assertEqual(payload["message"], "something happened")
        self.assertEqual(payload["request_id"], "json-request-id")
