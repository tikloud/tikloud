"""Shared pytest setup."""

from collections.abc import Iterator

import pytest
from django.utils import translation


@pytest.fixture(autouse=True)
def reset_active_language() -> Iterator[None]:
    """Keep the active gettext language from leaking between tests."""

    translation.deactivate_all()
    yield
    translation.deactivate_all()
