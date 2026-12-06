"""
Інтерфейси для виводу даних.

Ядро нічого не знає про консоль: воно лише каже "я можу бути показаним"
(Renderable) і вимагає від зовнішнього світу реалізацію Renderer.
Конкретні рендерери пише шар представлення (CLI або GUI).
"""

from abc import ABC, abstractmethod
from typing import Generic, Optional, TypeVar

T = TypeVar("T")


class Renderer(ABC, Generic[T]):
    @abstractmethod
    def render(self, item: T) -> str:
        """Перетворює об'єкт на готовий до виводу рядок."""


class Renderable(ABC):
    _renderer: Optional[Renderer] = None

    def use_renderer(self, renderer: Renderer) -> None:
        """Запам'ятовує рендерер за замовчуванням для цього об'єкта."""
        self._renderer = renderer

    def render(self, renderer: Optional[Renderer] = None) -> str:
        renderer = renderer or self._renderer
        if renderer is None:
            raise ValueError(f"Для {type(self).__name__} не вказано рендерер")
        return renderer.render(self)
