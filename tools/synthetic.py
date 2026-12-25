from win32com.client.dynamic import Dispatch


def synthetic(phrase, rate=0):
    voice = Dispatch("SAPI.SpVoice")
    stream = Dispatch("SAPI.SpMemoryStream")
    stream.Format.Type = 18  # 16 kHz, 16 bit, mono
    voice.Rate = rate
    voice.AudioOutputStream = stream
    voice.Speak(phrase + '<silence msec="1000"/>', 8)
    stream.Seek(0, 0)
    return stream
