import json
from pathlib import Path
from typing import List

from core.character import Character
from core.errors import CatalogError
from core.repository import CharacterRepository


def default_characters() -> List[Character]:
    """Тестові дані на випадок, коли файл ще не створено (заглушка)."""
    return [
        Character(1, "Мавка", "Дух лісу",
                  "Лісова діва з драми Лесі Українки.",
                  "https://example.com/images/mavka.png"),
        Character(2, "Котигорошко", "Воїн",
                  "Герой казки, що переміг змія.",
                  "https://example.com/images/kotyhoroshko.png"),
        Character(3, "Захар Беркут", "Ватажок",
                  "Старійшина тухольської громади.",
                  "https://example.com/images/berkut.png"),
    ]


class JsonCharacterRepository(CharacterRepository):
    def __init__(self, path):
        self.path = Path(path)

    def load(self) -> List[Character]:
        if not self.path.exists():
            return default_characters()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return [Character.from_dict(item) for item in raw]
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise CatalogError(f"Не вдалося прочитати {self.path}: {e}")

    def save(self, characters: List[Character]) -> None:
        data = [c.to_dict() for c in characters]
        tmp = self.path.with_suffix(".tmp")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # спершу пишемо у тимчасовий файл, щоб не зіпсувати старий при збої
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                           encoding="utf-8")
            tmp.replace(self.path)
        except OSError as e:
            raise CatalogError(f"Не вдалося зберегти {self.path}: {e.strerror or e}")
