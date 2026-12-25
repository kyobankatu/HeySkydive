from win32com.client.dynamic import Dispatch

from heyskydive.speech import english_token


def synthetic(phrase, rate=0):
    voice = Dispatch("SAPI.SpVoice")
    selected = english_token(voice.GetVoices())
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
