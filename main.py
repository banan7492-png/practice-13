"""
Каталог персонажів - консольний інтерфейс.

  python main.py                  інтерактивний режим
  python main.py list             виконати одну команду і вийти
  python main.py show "Мавка"     (рядки з пробілами беремо в лапки)
"""

import shlex
import sys
from pathlib import Path

from app import build_cli
from core.errors import CatalogError
from core.service import CharacterService
from data.json_repository import JsonCharacterRepository

STORAGE_FILE = Path(__file__).parent / "storage" / "characters.json"


def main(argv) -> int:
    try:
        service = CharacterService(JsonCharacterRepository(STORAGE_FILE))
    except CatalogError as e:
        print(f"Помилка: {e}")
        return 1

    cli = build_cli(service)

    # режим 1: команда передана аргументами - виконуємо й виходимо
    if argv:
        return 0 if cli.exec_command(shlex.join(argv)) else 1

    # режим 2: діалог
    cli.print("Каталог персонажів. Введіть help, щоб побачити команди.")
    cli.run()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
