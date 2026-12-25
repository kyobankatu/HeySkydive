import os
import threading

import pytest

from heyskydive import speech
from tools.synthetic import synthetic

pytestmark = pytest.mark.skipif(
    os.environ.get("HEY_SAPI_TEST") != "1", reason="English SAPI and English TTS required"
)


@pytest.mark.parametrize(
    "phrase",
    speech.PHRASES + speech.CONFUSABLES + ("Good morning", "What time is it"),
)
def test_speech(phrase):
    scores = []
    stop = threading.Event()
    timer = threading.Timer(8, stop.set)
    timer.start()
    try:
        speech.listen("", scores.append, stop, lambda: None, synthetic(phrase))
    finally:
        timer.cancel()
    assert not stop.is_set()
    assert any(s >= 0 for s in scores) == (phrase in speech.PHRASES), scores
