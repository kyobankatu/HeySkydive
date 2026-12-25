import os

import pytest

from heyskydive import speech
from tools.synthetic import recognize

pytestmark = pytest.mark.skipif(
    os.environ.get("HEY_SAPI_TEST") != "1",
    reason="English TTS and local recognizer required",
)


@pytest.mark.parametrize(
    "phrase",
    speech.PHRASES + speech.CONFUSABLES + ("Good morning", "What time is it"),
)
def test_speech(phrase):
    scores = recognize(phrase)
    assert any(s >= 0 for s in scores) == (phrase in speech.PHRASES), scores
