from typing import List, Optional

from core.character import Character
from core.errors import CatalogError
from core.repository import CharacterRepository

MAX_NAME_LENGTH = 40


class CharacterService:
    def __init__(self, repository: CharacterRepository):
        self._repository = repository
        self._characters: List[Character] = repository.load()
        self.dirty = False  # є зміни, яких ще немає у сховищі

    # --- читання

    def all(self, role: Optional[str] = None) -> List[Character]:
        if role is None:
            return list(self._characters)
        wanted = role.strip().casefold()
        return [c for c in self._characters if c.role.casefold() == wanted]

    def find(self, query: str) -> Character:
        """Шукає за id або за іменем (точним чи за унікальною частиною)."""
        query = query.strip()
        if not query:
            raise CatalogError("Не вказано id або ім'я персонажа")

        if query.isdigit():
            for character in self._characters:
                if character.id == int(query):
                    return character
            raise CatalogError(f"Персонажа з id {query} не знайдено")

        wanted = query.casefold()
        for character in self._characters:
            if character.name.casefold() == wanted:
                return character

        matches = [c for c in self._characters if wanted in c.name.casefold()]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            names = ", ".join(c.name for c in matches)
            raise CatalogError(f"Під запит підходить кілька персонажів: {names}")
        raise CatalogError(f"Персонажа «{query}» не знайдено")

    # --- перевірки (їх же використовує діалог створення)

    def check_name(self, name: str) -> None:
        name = name.strip()
        if not name:
            raise CatalogError("Ім'я не може бути порожнім")
        if len(name) > MAX_NAME_LENGTH:
            raise CatalogError(f"Ім'я задовге (максимум {MAX_NAME_LENGTH} символів)")
        if any(c.name.casefold() == name.casefold() for c in self._characters):
            raise CatalogError(f"Персонаж «{name}» уже існує")

    @staticmethod
    def check_role(role: str) -> None:
        if not role.strip():
            raise CatalogError("Роль не може бути порожньою")

    @staticmethod
    def check_image_url(url: str) -> None:
        url = url.strip()
        if url and not url.startswith(("http://", "https://")):
            raise CatalogError("Посилання на графіку має починатися з http:// або https://")

    # --- зміни

    def create(self, name: str, role: str, description: str = "",
               image_url: str = "") -> Character:
        self.check_name(name)
        self.check_role(role)
        self.check_image_url(image_url)

        next_id = max((c.id for c in self._characters), default=0) + 1
        character = Character(next_id, name.strip(), role.strip(),
                              description.strip(), image_url.strip())
        self._characters.append(character)
        self.dirty = True
        return character

    def delete(self, query: str) -> Character:
        character = self.find(query)
        self._characters.remove(character)
        self.dirty = True
        return character

    # --- сховище

    def save(self) -> None:
        self._repository.save(self._characters)
        self.dirty = False

    def refresh(self) -> int:
        """Перечитує дані зі сховища, незбережені зміни губляться."""
        self._characters = self._repository.load()
        self.dirty = False
        return len(self._characters)
