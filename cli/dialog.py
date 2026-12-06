from typing import Callable, Optional

from cli.errors import CommandError
from core.errors import CatalogError

YES = ("т", "так", "y", "yes")
NO = ("н", "ні", "n", "no")


class Dialog:
    """Запитання користувачу. Ввід і вивід передаються ззовні, тому це легко тестувати."""

    def __init__(self, input_fn: Callable[[str], str], output: Callable[[str], None]):
        self._input = input_fn
        self._output = output

    def _read(self, prompt: str) -> str:
        try:
            return self._input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            self._output("")
            raise CommandError("Діалог скасовано")

    def ask(self, question: str, default: str = "", required: bool = True,
            validator: Optional[Callable[[str], None]] = None) -> str:
        suffix = f" [{default}]" if default else ""
        while True:
            answer = self._read(f"{question}{suffix}: ") or default
            if required and not answer:
                self._output("Це поле обов'язкове")
                continue
            if validator is not None:
                try:
                    validator(answer)
                except CatalogError as e:
                    self._output(f"  {e}")
                    continue
            return answer

    def confirm(self, question: str, default: bool = False) -> bool:
        hint = "[Т/н]" if default else "[т/Н]"
        while True:
            answer = self._read(f"{question} {hint}: ").lower()
            if not answer:
                return default
            if answer in YES:
                return True
            if answer in NO:
                return False
            self._output("Відповідайте 'т' (так) або 'н' (ні)")
