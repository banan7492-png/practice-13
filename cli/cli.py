import difflib
from typing import Callable, Dict, List, Optional

from cli.args import ArgParser
from cli.command import Command
from cli.dialog import Dialog
from cli.errors import CommandError
from cli.graphics import RED, colored
from cli.strategy import CommandStrategy
from core.errors import CatalogError
from core.rendering import Renderable, Renderer


class CLI:
    """
    Фасад командного інтерфейсу. Зовнішній код працює лише з ним:
      use_strategy      - підключити набір команд
      register_renderer - навчити CLI показувати певний тип даних
      exec_command      - виконати один рядок команди
      display           - вивести об'єкт, який вміє бути показаним
      run               - інтерактивний цикл
    """

    def __init__(self, input_fn: Callable[[str], str] = input,
                 output: Callable[[str], None] = print,
                 prompt: str = "catalog> "):
        self._input = input_fn
        self._output = output
        self._prompt = prompt
        self._parser = ArgParser()
        self._strategies: List[CommandStrategy] = []
        self._renderers: Dict[type, Renderer] = {}
        self._running = False
        self.dialog = Dialog(input_fn, output)

    # --- налаштування

    def use_strategy(self, strategy: CommandStrategy) -> None:
        clash = set(strategy.get_command_selectors()) & set(self._all_selectors())
        if clash:
            raise ValueError(f"Команди вже зареєстровані: {', '.join(sorted(clash))}")
        self._strategies.append(strategy)

    def register_renderer(self, renderable_type: type, renderer: Renderer) -> None:
        self._renderers[renderable_type] = renderer

    @property
    def strategies(self) -> List[CommandStrategy]:
        return list(self._strategies)

    def find_command(self, selector: str) -> Optional[Command]:
        for strategy in self._strategies:
            command = strategy.find_command(selector)
            if command is not None:
                return command
        return None

    # --- вивід

    def print(self, text: str = "") -> None:
        self._output(text)

    def display(self, item: Renderable) -> None:
        for kind in type(item).__mro__:
            if kind in self._renderers:
                self._output(item.render(self._renderers[kind]))
                return
        raise CommandError(f"Немає рендерера для {type(item).__name__}")

    # --- виконання

    def exec_command(self, raw: str) -> bool:
        """Виконує рядок команди. Повертає False, якщо сталася помилка користувача."""
        try:
            selector, args = self._parser.parse_args(raw)
            if not selector:
                return True

            strategy = self._find_strategy(selector)
            if strategy is None:
                raise CommandError(self._unknown_message(selector))
            strategy.exec_command(selector, args)
            return True
        except (CommandError, CatalogError) as e:
            self._output(colored(f"Помилка: {e}", RED))
            return False

    def run(self) -> None:
        self._running = True
        while self._running:
            try:
                raw = self._input(self._prompt)
            except EOFError:
                self._output("")
                break
            except KeyboardInterrupt:
                self._output("\n(для виходу введіть exit)")
                continue
            self.exec_command(raw)

    def stop(self) -> None:
        self._running = False

    # --- всередині

    def _all_selectors(self) -> List[str]:
        return [s for strategy in self._strategies for s in strategy.get_command_selectors()]

    def _find_strategy(self, selector: str) -> Optional[CommandStrategy]:
        for strategy in self._strategies:
            if selector in strategy.get_command_selectors():
                return strategy
        return None

    def _unknown_message(self, selector: str) -> str:
        message = f"Невідома команда '{selector}'."
        close = difflib.get_close_matches(selector, self._all_selectors(), n=1)
        if close:
            message += f" Можливо, ви мали на увазі '{close[0]}'?"
        return message + " Список команд: help"
