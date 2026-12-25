"""SAPI in-process recognition. COM objects stay on the listening thread."""

import time

import pythoncom
import pywintypes
from win32com.client.dynamic import Dispatch
from win32com.server.policy import EventHandlerPolicy
from win32com.server.util import wrap

PHRASES = ("ヘイ スカイダイブ", "ヘイ スカイダイヴ", "ヘイスカイダイブ", "Hey Skydive")


def devices():
    tokens = Dispatch("SAPI.SpInprocRecognizer").GetAudioInputs()
    return {
        tokens.Item(i).Id: tokens.Item(i).GetDescription() for i in range(tokens.Count)
    }


class Events:
    # ISpeechRecoContextEvents
    iid = pywintypes.IID("{7B8FCB42-0E9D-4F00-A048-7B04D6179D3D}")
    _public_methods_ = []
    _dispid_to_func_ = {2: "ended", 7: "recognized", 11: "rejected", 17: "level"}

    def _query_interface_(self, iid):
        if iid == self.iid:
            return wrap(self, usePolicy=EventHandlerPolicy)

    def __init__(self, report):
        self.report = report
        self.done = False
        self.scores = []

    def level(self, number, position, level):
        self.report("level", level)

    def rejected(self, *args):
        self.report("heard", "音声あり • 呼びかけと一致しません")

    def ended(self, *args):
        self.done = True

    def recognized(self, number, position, kind, result):
        rule = Dispatch(result).PhraseInfo.Rule
        if rule.Name == "wake":
            confidence = rule.EngineConfidence
            self.report("heard", f"候補を検出 • 確信度 {confidence:.2f}")
            if confidence <= 0:
                self.scores.append(rule.Confidence)
            elif confidence >= 0.75:
                self.scores.append(
                    1 if confidence >= 0.92 else 0 if confidence >= 0.85 else -1
                )
        else:
            self.report("heard", "似た発音を除外しました")


def listen(device, emit, stop, ready, stream=None, report=None):
    recognizer = Dispatch("SAPI.SpInprocRecognizer")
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
            raise OSError("選択したマイクが見つかりません")
        recognizer.AudioInput = token
    else:
        recognizer.AudioInputStream = Dispatch("SAPI.SpMMAudioIn")
    context = recognizer.CreateRecoContext()
    context.EventInterests = 16 | 1 | (512 | 65536 if report else 0)
    grammar = context.CreateGrammar(1)
    rule = grammar.Rules.Add("wake", 33, 1)
    for phrase in PHRASES:
        rule.InitialState.AddWordTransition(None, phrase)
    reject = grammar.Rules.Add("ignore", 33, 2)
    for other in ("ヘイ スカイプ", "ヘイ スカイ", "スカイダイブ"):
        reject.InitialState.AddWordTransition(None, other)
    grammar.Rules.Commit()
    events = Events(report or (lambda *_: None))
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
                raise OSError("音声入力が停止しました")
            if stream is None and time.monotonic() >= check:
                if recognizer.State == 0 or (device and device not in devices()):
                    raise OSError("マイクを再接続しています")
                check = time.monotonic() + 3
    finally:
        point.Unadvise(cookie)
        recognizer.State = 3


def synthetic(phrase, rate=0):
    voice = Dispatch("SAPI.SpVoice")
    stream = Dispatch("SAPI.SpMemoryStream")
    stream.Format.Type = 18  # 16 kHz, 16 bit, mono
    voice.Rate = rate
    voice.AudioOutputStream = stream
    voice.Speak(phrase + '<silence msec="1000"/>', 8)
    stream.Seek(0, 0)
    return stream
