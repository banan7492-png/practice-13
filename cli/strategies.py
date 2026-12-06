"""
Конкретні команди та їхні стратегії.

Три категорії з методички плюс службова:
  InfoStrategy    - вивід інформації
  ActionStrategy  - трансформативні дії (змінюють дані)
  InfraStrategy   - інфраструктурні дії (сховище)
  SessionStrategy - допомога та вихід
"""

from cli.args import Args
from cli.cli import CLI
from cli.command import Command
from cli.errors import CommandError
from cli.graphics import BOLD, GREEN, YELLOW, colored, table
from cli.strategy import CommandStrategy
from core.character import CharacterList
from core.service import CharacterService


class ServiceCommand(Command):
    """Команда, якій потрібні сервіс ядра та CLI (для виводу й діалогів)."""

    def __init__(self, service: CharacterService, cli: CLI):
        self.service = service
        self.cli = cli


# ---------------------------------------------------------------- вивід

class ListCommand(ServiceCommand):
    name = "list"
    aliases = ("ls",)
    description = "Показати всіх персонажів (можна відфільтрувати за роллю)"
    usage = "list [--role=Роль]"

    def execute(self, args: Args) -> None:
        role = args.get("role")
        title = f"Персонажі (роль: {role})" if role else "Персонажі"
        self.cli.display(CharacterList(self.service.all(role), title))


class ShowCommand(ServiceCommand):
    name = "show"
    aliases = ("info",)
    description = "Показати інформацію про персонажа та посилання на його графіку"
    usage = "show <id або ім'я>"

    def execute(self, args: Args) -> None:
        if not args.positional:
            raise CommandError(f"Вкажіть id або ім'я. Приклад: {self.usage}")
        self.cli.display(self.service.find(args.text()))


class InfoStrategy(CommandStrategy):
    title = "Вивід інформації"

    def __init__(self, service: CharacterService, cli: CLI):
        super().__init__()
        self.register_command(ListCommand(service, cli))
        self.register_command(ShowCommand(service, cli))


# ---------------------------------------------------------------- дії

class CreateCommand(ServiceCommand):
    name = "create"
    aliases = ("new",)
    description = "Створити нового персонажа (через діалог або опції)"
    usage = "create [--name=.. --role=.. --desc=.. --image=..]"

    def execute(self, args: Args) -> None:
        if not args.options:
            self.cli.print("Новий персонаж (Ctrl+C - скасувати)")

        name = self._value(args, "name", "Ім'я", self.service.check_name)
        role = self._value(args, "role", "Роль", self.service.check_role)
        description = self._value(args, "desc", "Опис", required=False)
        image = self._value(args, "image", "Посилання на графіку (http...)",
                            self.service.check_image_url, required=False)

        character = self.service.create(name, role, description, image)
        self.cli.print(colored(f"Створено: {character.name} (id {character.id})", GREEN))
        self.cli.print("Зміни поки що тільки в пам'яті, щоб записати їх у файл: save")

    def _value(self, args, key, question, validator=None, required=True):
        """Бере значення з опції, а якщо її нема - питає користувача."""
        if args.has(key):
            value = args.get(key)
            if validator is not None:
                validator(value)  # помилка тут перериває команду
            return value
        if args.options and not required:
            return ""  # користувач задав опції - необов'язкові поля не перепитуємо
        return self.cli.dialog.ask(question, required=required, validator=validator)


class DeleteCommand(ServiceCommand):
    name = "delete"
    aliases = ("rm",)
    description = "Видалити персонажа"
    usage = "delete <id або ім'я> [--yes]"

    def execute(self, args: Args) -> None:
        if not args.positional:
            raise CommandError(f"Вкажіть id або ім'я. Приклад: {self.usage}")

        character = self.service.find(args.text())
        if not args.has("yes"):
            if not self.cli.dialog.confirm(f"Видалити «{character.name}»?"):
                self.cli.print("Скасовано")
                return
        self.service.delete(str(character.id))
        self.cli.print(colored(f"Видалено: {character.name}", YELLOW))


class ActionStrategy(CommandStrategy):
    title = "Дії"

    def __init__(self, service: CharacterService, cli: CLI):
        super().__init__()
        self.register_command(CreateCommand(service, cli))
        self.register_command(DeleteCommand(service, cli))


# ---------------------------------------------------------------- інфраструктура

class SaveCommand(ServiceCommand):
    name = "save"
    description = "Зберегти персонажів у файл"
    usage = "save"

    def execute(self, args: Args) -> None:
        self.service.save()
        self.cli.print(colored("Збережено", GREEN))


class RefreshCommand(ServiceCommand):
    name = "refresh"
    aliases = ("reload",)
    description = "Оновити список зі сховища (незбережені зміни зникнуть)"
    usage = "refresh"

    def execute(self, args: Args) -> None:
        if self.service.dirty:
            if not self.cli.dialog.confirm("Є незбережені зміни, вони зникнуть. Продовжити?"):
                self.cli.print("Скасовано")
                return
        count = self.service.refresh()
        self.cli.print(f"Оновлено, персонажів: {count}")
        self.cli.display(CharacterList(self.service.all()))


class InfraStrategy(CommandStrategy):
    title = "Сховище"

    def __init__(self, service: CharacterService, cli: CLI):
        super().__init__()
        self.register_command(SaveCommand(service, cli))
        self.register_command(RefreshCommand(service, cli))


# ---------------------------------------------------------------- службові

class HelpCommand(Command):
    name = "help"
    aliases = ("?",)
    description = "Список команд або довідка по одній з них"
    usage = "help [команда]"

    def __init__(self, cli: CLI):
        self.cli = cli

    def execute(self, args: Args) -> None:
        if args.positional:
            self._show_one(args.positional[0].lower())
            return

        for strategy in self.cli.strategies:
            rows = [(cmd.usage or cmd.name, cmd.description) for cmd in strategy.commands()]
            self.cli.print(colored(strategy.title, BOLD))
            self.cli.print(table(["Команда", "Опис"], rows, max_width=60))
            self.cli.print()

    def _show_one(self, selector: str) -> None:
        command = self.cli.find_command(selector)
        if command is None:
            raise CommandError(f"Невідома команда '{selector}'")
        self.cli.print(f"{command.name} - {command.description}")
        self.cli.print(f"Використання: {command.usage or command.name}")
        if command.aliases:
            self.cli.print(f"Скорочено:    {', '.join(command.aliases)}")


class ExitCommand(Command):
    name = "exit"
    aliases = ("quit", "q")
    description = "Вийти з програми"
    usage = "exit"

    def __init__(self, service: CharacterService, cli: CLI):
        self.service = service
        self.cli = cli

    def execute(self, args: Args) -> None:
        if self.service.dirty and self.cli.dialog.confirm("Є незбережені зміни. Зберегти?", True):
            self.service.save()
            self.cli.print(colored("Збережено", GREEN))
        self.cli.stop()


class SessionStrategy(CommandStrategy):
    title = "Загальні"

    def __init__(self, service: CharacterService, cli: CLI):
        super().__init__()
        self.register_command(HelpCommand(cli))
        self.register_command(ExitCommand(service, cli))
