from dataclasses import dataclass
from typing import Iterable, List

from core.rendering import Renderable


@dataclass
class Character(Renderable):
    id: int
    name: str
    role: str
    description: str = ""
    image_url: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "description": self.description,
            "image_url": self.image_url,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Character":
        return cls(
            id=int(data["id"]),
            name=data["name"],
            role=data["role"],
            description=data.get("description", ""),
            image_url=data.get("image_url", ""),
        )


class CharacterList(Renderable):
    """Обгортка над списком, щоб його теж можна було показати через рендерер."""

    def __init__(self, characters: Iterable[Character], title: str = "Персонажі"):
        self.characters: List[Character] = list(characters)
        self.title = title
