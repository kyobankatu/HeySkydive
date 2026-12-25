import pytest

from heyskydive.i18n import current_language, set_language


@pytest.fixture(autouse=True)
def restore_language():
    original = current_language()
    yield
    set_language(original)
