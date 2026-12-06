from typing import Dict, List, Optional

from cli.args import Args
from cli.command import Command


class CommandStrategy:
    """
    Група споріднених команд (вивід, дії, інфраструктура...).
    CLI знає тільки цей інтерфейс і нічого не знає про конкретні команди.
    """
    title = "Команди"

    def __init__(self):
        self._by_selector: Dict[str, Command] = {}
        self._commands: List[Command] = []

    def register_command(self, command: Command) -> None:
        selectors = (command.name, *command.aliases)
        for selector in selectors:
            if selector in self._by_selector:
                raise ValueError(f"Команда '{selector}' вже зареєстрована")
        for selector in selectors:
            self._by_selector[selector] = command
        self._commands.append(command)

    def get_command_selectors(self) -> List[str]:
        return list(self._by_selector)

    def commands(self) -> List[Command]:
        return list(self._commands)

    def find_command(self, selector: str) -> Optional[Command]:
        return self._by_selector.get(selector)

    def exec_command(self, selector: str, args: Args) -> None:
        self._by_selector[selector].execute(args)
