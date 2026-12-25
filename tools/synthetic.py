import threading
from functools import lru_cache

from win32com.client.dynamic import Dispatch

from heyskydive import english, speech


def synthetic(phrase, rate=0):
    voice = Dispatch("SAPI.SpVoice")
    selected = speech.english_token(voice.GetVoices())
    if selected is None:
        raise OSError("English text-to-speech voice not found.")
    voice.Voice = selected[0]
    stream = Dispatch("SAPI.SpMemoryStream")
    stream.Format.Type = 18  # 16 kHz, 16 bit, mono
    voice.Rate = rate
    voice.AudioOutputStream = stream
    voice.Speak(phrase + '<silence msec="1000"/>', 8)
    stream.Seek(0, 0)
    return stream


@lru_cache(maxsize=1)
def detector():
    return english.Detector()


def recognize(phrase, rate=0):
    stream = synthetic(phrase, rate)
    scores = []
    stop = threading.Event()
    timer = threading.Timer(8, stop.set)
    timer.start()
    try:
        speech.listen("", scores.append, stop, lambda: None, stream)
        if stop.is_set():
            raise TimeoutError("SAPI did not finish the input stream")
    except speech.EnglishRecognizerMissing:
        model = detector()
        model.recognizer.Reset()
        pcm = bytes(stream.GetData()) + bytes(english.RATE * 2)
        size = english.FRAMES * 2
        for i in range(0, len(pcm), size):
            score = model.process(pcm[i : i + size])
            if score is not None:
                scores.append(score)
    finally:
        timer.cancel()
    return scores
