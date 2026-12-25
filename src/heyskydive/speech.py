"""SAPI in-process recognition. COM objects stay on the listening thread."""

import time

import pythoncom
import pywintypes
from win32com.client.dynamic import Dispatch
from win32com.server.policy import EventHandlerPolicy
from win32com.server.util import wrap

PHRASES = ("Hey Skydive",)
CONFUSABLES = (
    "Hey",
    "Skydive",
    "Hey Sky",
    "Hey Skype",
    "Hey Sky Drive",
    "Hey Sky Five",
    "Hey Sky High",
    "Hey Skydiving",
    "Hey Skydiver",
    "Hey Sky Guy",
    "Hey Siri",
)


class EnglishRecognizerMissing(OSError):
    pass


def english_token(tokens):
    """Return a SAPI token and LANGID, preferring US English."""
    fallback = None
    for i in range(tokens.Count):
        token = tokens.Item(i)
        # SAPI stores hexadecimal LANGIDs separated by semicolons.
        for value in token.GetAttribute("Language").split(";"):
            try:
                language = int(value, 16)
            except ValueError:
                continue
            if language == 0x0409:
                return token, language
            if language & 0x3FF == 0x09 and fallback is None:
                fallback = token, language
    return fallback


def devices():
    tokens = Dispatch("SAPI.SpInprocRecognizer").GetAudioInputs()
    return {
        tokens.Item(i).Id: tokens.Item(i).GetDescription() for i in range(tokens.Count)
    }


def confidence_score(confidence):
    if confidence >= 0.92:
        return 1
    if confidence >= 0.85:
        return 0
    if confidence >= 0.75:
        return -1
    return None


class Events:
    # ISpeechRecoContextEvents
    iid = pywintypes.IID("{7B8FCB42-0E9D-4F00-A048-7B04D6179D3D}")
    _public_methods_ = []
    _dispid_to_func_ = {2: "ended", 7: "recognized"}

    def _query_interface_(self, iid):
        if iid == self.iid:
            return wrap(self, usePolicy=EventHandlerPolicy)

    def __init__(self):
        self.done = False
        self.scores = []

    def ended(self, *args):
        self.done = True

    def recognized(self, number, position, kind, result):
        rule = Dispatch(result).PhraseInfo.Rule
        if rule.Name == "wake":
            confidence = rule.EngineConfidence
            if confidence <= 0:
                self.scores.append(rule.Confidence)
            elif (score := confidence_score(confidence)) is not None:
                self.scores.append(score)


def listen(device, emit, stop, ready, stream=None):
    recognizer = Dispatch("SAPI.SpInprocRecognizer")
    selected = english_token(recognizer.GetRecognizers())
    if selected is None:
        raise EnglishRecognizerMissing("English speech recognition is not installed.")
    token, language = selected
    recognizer.Recognizer = token
    if stream is not None:
        recognizer.AudioInputStream = stream
    elif device:
        inputs = recognizer.GetAudioInputs()
        token = next(
            (
                inputs.Item(i)
                for i in range(inputs.Count)
                if inputs.Item(i).Id == device
            ),
            None,
        )
        if token is None:
            raise OSError("Selected microphone not found.")
        recognizer.AudioInput = token
    else:
        recognizer.AudioInputStream = Dispatch("SAPI.SpMMAudioIn")
    context = recognizer.CreateRecoContext()
    context.EventInterests = 16 | 1
    grammar = context.CreateGrammar(1)
    grammar.Reset(language)
    rule = grammar.Rules.Add("wake", 33, 1)
    for phrase in PHRASES:
        rule.InitialState.AddWordTransition(None, phrase)
    reject = grammar.Rules.Add("ignore", 33, 2)
    for other in CONFUSABLES:
        reject.InitialState.AddWordTransition(None, other)
    grammar.Rules.Commit()
    events = Events()
    container = context._oleobj_.QueryInterface(pythoncom.IID_IConnectionPointContainer)
    point = container.FindConnectionPoint(events.iid)
    cookie = point.Advise(wrap(events, usePolicy=EventHandlerPolicy))
    try:
        grammar.CmdSetRuleState("wake", 1)
        grammar.CmdSetRuleState("ignore", 1)
        ready()
        check = time.monotonic() + 3
        while not stop.wait(0.04):
            pythoncom.PumpWaitingMessages()
            while events.scores:
                emit(events.scores.pop(0))
            if events.done:
                if stream is not None:
                    return
                raise OSError("Audio input stopped.")
            if stream is None and time.monotonic() >= check:
                if recognizer.State == 0 or (device and device not in devices()):
                    raise OSError("Reconnecting microphone.")
                check = time.monotonic() + 3
    finally:
        point.Unadvise(cookie)
        recognizer.State = 3
