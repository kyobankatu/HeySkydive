from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from heyskydive import speech
from tools import synthetic


def tokens(*languages):
    items = []
    for language in languages:
        token = Mock()
        token.GetAttribute.return_value = language
        items.append(token)
    return SimpleNamespace(Count=len(items), Item=items.__getitem__)


@pytest.mark.parametrize(
    "languages, index, langid",
    [
        (("411", "809", "0409"), 2, 0x409),
        (("411", "C09"), 1, 0xC09),
        (("invalid", "411;409"), 1, 0x409),
    ],
)
def test_english_grammar(monkeypatch, languages, index, langid):
    recognizer = Mock()
    engines = tokens(*languages)
    recognizer.GetRecognizers.return_value = engines
    context, grammar = Mock(), Mock()
    recognizer.CreateRecoContext.return_value = context
    context.CreateGrammar.return_value = grammar
    wake, ignore = Mock(), Mock()
    grammar.Rules.Add.side_effect = [wake, ignore]
    monkeypatch.setattr(speech, "Dispatch", Mock(return_value=recognizer))
    monkeypatch.setattr(speech, "wrap", Mock())
    stream = object()
    speech.listen("", Mock(), Mock(), Mock(), stream)

    assert recognizer.Recognizer is engines.Item(index)
    assert recognizer.AudioInputStream is stream
    grammar.Reset.assert_called_once_with(langid)
    wake.InitialState.AddWordTransition.assert_called_once_with(None, "Hey Skydive")
    assert {"Hey Sky Drive", "Hey Skype", "Hey Skydiving"} <= set(speech.CONFUSABLES)
    assert "Hey Skydive" not in speech.CONFUSABLES
    ignore.InitialState.AddWordTransition.assert_has_calls(
        [call(None, phrase) for phrase in speech.CONFUSABLES]
    )
    grammar.CmdSetRuleState.assert_has_calls([call("wake", 1), call("ignore", 1)])


@pytest.mark.parametrize("languages", [(), ("411", "407")])
def test_missing_english_before_audio(monkeypatch, languages):
    recognizer = Mock()
    recognizer.GetRecognizers.return_value = tokens(*languages)
    dispatch = Mock(return_value=recognizer)
    monkeypatch.setattr(speech, "Dispatch", dispatch)
    with pytest.raises(speech.EnglishRecognizerMissing):
        speech.listen("", Mock(), Mock(), Mock())
    dispatch.assert_called_once_with("SAPI.SpInprocRecognizer")
    recognizer.CreateRecoContext.assert_not_called()


def test_ignore_rule_never_emits(monkeypatch):
    result = Mock()
    rule = result.PhraseInfo.Rule
    rule.Name = "ignore"
    rule.EngineConfidence = 1.0
    monkeypatch.setattr(speech, "Dispatch", lambda obj: obj)
    events = speech.Events()
    events.recognized(0, 0, 0, result)
    assert events.scores == []
    rule.Name = "wake"
    events.recognized(0, 0, 0, result)
    assert events.scores == [1]


def test_synthesis_uses_english_memory_stream(monkeypatch):
    voice, stream = Mock(), Mock()
    voices = tokens("411", "809", "409")
    voice.GetVoices.return_value = voices
    monkeypatch.setattr(synthetic, "Dispatch", Mock(side_effect=[voice, stream]))
    assert synthetic.synthetic("Hey Skydive") is stream
    assert voice.Voice is voices.Item(2)
    assert voice.AudioOutputStream is stream


def test_missing_english_voice_does_not_speak(monkeypatch):
    voice = Mock()
    voice.GetVoices.return_value = tokens("411")
    monkeypatch.setattr(synthetic, "Dispatch", Mock(return_value=voice))
    with pytest.raises(OSError, match="English text-to-speech voice not found"):
        synthetic.synthetic("Hey Skydive")
    voice.Speak.assert_not_called()
