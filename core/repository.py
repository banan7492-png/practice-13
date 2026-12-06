from abc import ABC, abstractmethod
from typing import List

from core.character import Character


class CharacterRepository(ABC):
    """Те, що ядро вимагає від шару даних. Реалізація живе в data/."""

    @abstractmethod
    def load(self) -> List[Character]:
        ...

    @abstractmethod
    def save(self, characters: List[Character]) -> None:
        ...
