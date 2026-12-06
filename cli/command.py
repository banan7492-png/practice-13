from abc import ABC, abstractmethod
from typing import Tuple

from cli.args import Args


class Command(ABC):
    """Одна команда консолі. Нащадки задають назву, опис і логіку в execute."""
    name: str = ""
    aliases: Tuple[str, ...] = ()
    description: str = ""
    usage: str = ""

    @abstractmethod
    def execute(self, args: Args) -> None:
        ...
