import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .i18n import LANGUAGES, system_language, t

ROOT = Path(os.environ.get("APPDATA", Path.home())) / "HeySkydive"
CONFIG = ROOT / "config.json"
KEYS = {"ctrl": 17, "shift": 16, "alt": 18, "space": 32}
KEYS.update({f"f{i}": 111 + i for i in range(1, 13)})
KEYS.update({chr(i).lower(): i for i in range(65, 91)})


def keys(hotkey):
    parts = hotkey.lower().split("+")
    if (
        len(parts) < 2
        or len(set(parts)) != len(parts)
        or not set(parts[:-1]) <= {"ctrl", "alt", "shift"}
        or parts[-1] in {"ctrl", "alt", "shift"}
        or parts[-1] not in KEYS
    ):
        raise ValueError(t("invalid_shortcut"))
    return [KEYS[p] for p in parts]


@dataclass(frozen=True)
class Config:
    microphone: str = ""
    sensitivity: int = 1
    cooldown_seconds: int = 5
    hotkey: str = "Ctrl+Shift+Space"
    notification_sound: bool = True
    start_with_windows: bool = False
    detector: str = "SAPI"
    voice_mode: bool = False
    language: str = field(default_factory=system_language)

    def __post_init__(self):
        if (
            type(self.sensitivity) is not int
            or self.sensitivity not in range(3)
            or type(self.cooldown_seconds) is not int
            or not 1 <= self.cooldown_seconds <= 120
            or type(self.notification_sound) is not bool
            or type(self.start_with_windows) is not bool
            or type(self.voice_mode) is not bool
            or not isinstance(self.microphone, str)
            or not isinstance(self.hotkey, str)
            or self.language not in LANGUAGES
            or self.detector not in ("SAPI", "openWakeWord")
        ):
            raise ValueError(t("invalid_config"))
        keys(self.hotkey)

    @classmethod
    def load(cls, path=CONFIG):
        data = json.loads(path.read_text("utf-8")) if path.exists() else {}
        if not isinstance(data, dict):
            raise ValueError(t("invalid_config"))
        if data.get("language", "system") == "system":
            data.pop("language", None)
            initial = cls(**data)
            initial.save(path)
            return initial
        return cls(**data)

    def save(self, path=CONFIG):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(path)


class Gate:
    def __init__(self):
        self.until = 0

    def accept(self, config, score):
        now = time.monotonic()
        if now < self.until or score < 1 - config.sensitivity:
            return False
        self.until = now + config.cooldown_seconds
        return True
