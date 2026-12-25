from types import SimpleNamespace

import pytest

from heyskydive import i18n
from heyskydive.config import Config
from heyskydive.i18n import current_language, set_language, t


@pytest.fixture(autouse=True)
def restore_language():
    original = current_language()
    yield
    set_language(original)


@pytest.mark.parametrize(
    "langid, expected", [(0x0411, "ja"), (0x0409, "en"), (0x0412, "en"), (0, "en")]
)
def test_system_uses_windows_display_language(monkeypatch, langid, expected):
    kernel = SimpleNamespace(GetUserDefaultUILanguage=lambda: langid)
    monkeypatch.setattr(i18n.ctypes, "windll", SimpleNamespace(kernel32=kernel))
    set_language("ja" if expected == "en" else "en")
    set_language(Config().language)
    assert current_language() == expected


@pytest.mark.parametrize(
    "language, listening, invalid, shortcut",
    [
        ("en", "Listening", "Invalid settings.", "Try a shortcut"),
        ("ja", "待機中", "設定値が範囲外です", "例 Ctrl"),
    ],
)
def test_explicit_language_and_validation(language, listening, invalid, shortcut):
    set_language(language)
    assert current_language() == language
    assert t("listening") == listening
    with pytest.raises(ValueError) as error:
        Config(language="fr")
    assert str(error.value) == invalid
    with pytest.raises(ValueError, match=shortcut):
        Config(hotkey="Ctrl")
    with pytest.raises(ValueError):
        set_language("fr")
    assert current_language() == language


def test_language_roundtrip_and_legacy_config(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"sensitivity": 2}', encoding="utf-8")
    assert Config.load(path) == Config(sensitivity=2)
    for language in ("ja", "en"):
        cfg = Config(language=language)
        cfg.save(path)
        assert Config.load(path) == cfg


@pytest.mark.parametrize("legacy", [False, True])
def test_windows_language_only_used_once(tmp_path, monkeypatch, legacy):
    path = tmp_path / "config.json"
    if legacy:
        path.write_text('{"language":"system","voice_mode":true}', encoding="utf-8")
    kernel = SimpleNamespace(GetUserDefaultUILanguage=lambda: 0x0411)
    monkeypatch.setattr(i18n.ctypes, "windll", SimpleNamespace(kernel32=kernel))
    assert Config.load(path) == Config(language="ja", voice_mode=legacy)
    kernel.GetUserDefaultUILanguage = lambda: 0x0409
    assert Config.load(path) == Config(language="ja", voice_mode=legacy)
    with pytest.raises(ValueError):
        Config(language="system")
