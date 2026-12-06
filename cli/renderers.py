"""Те, як ядро виглядає в консолі. Реалізації Renderer з core."""

from core.character import Character, CharacterList
from core.rendering import Renderer
from cli.graphics import BOLD, CYAN, colored, table


class CharacterRenderer(Renderer[Character]):
    def render(self, c: Character) -> str:
        lines = [
            colored(c.name, BOLD) + f"  (id {c.id})",
            f"Роль:     {c.role}",
            f"Опис:     {c.description or '-'}",
            f"Графіка:  {colored(c.image_url, CYAN) if c.image_url else 'немає'}",
        ]
        return "\n".join(lines)


class CharacterListRenderer(Renderer[CharacterList]):
    def render(self, items: CharacterList) -> str:
        if not items.characters:
            return f"{items.title}: список порожній"

        rows = [(c.id, c.name, c.role, c.description) for c in items.characters]
        return "\n".join([
            colored(items.title, BOLD),
            table(["ID", "Ім'я", "Роль", "Опис"], rows),
            f"Всього: {len(items.characters)}",
        ])
