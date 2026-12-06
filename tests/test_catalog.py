import tempfile
import unittest
from pathlib import Path

from app import build_cli
from cli.args import ArgParser
from cli.errors import CommandError
from cli.strategy import CommandStrategy
from core.character import Character
from core.errors import CatalogError
from core.repository import CharacterRepository
from core.service import CharacterService
from data.json_repository import JsonCharacterRepository


class MemoryRepository(CharacterRepository):
    """Сховище в пам'яті - щоб тести не чіпали диск."""

    def __init__(self):
        self.stored = [
            Character(1, "Мавка", "Дух", "лісова діва", "https://x.io/m.png"),
            Character(2, "Лукаш", "Музикант", "", ""),
        ]
        self.saves = 0

    def load(self):
        return [Character(**c.to_dict()) for c in self.stored]

    def save(self, characters):
        self.stored = [Character(**c.to_dict()) for c in characters]
        self.saves += 1


class Session:
    """Збирає CLI з підробленим вводом/виводом."""

    def __init__(self, answers=()):
        self.repo = MemoryRepository()
        self.service = CharacterService(self.repo)
        self.answers = list(answers)
        self.lines = []
        self.cli = build_cli(self.service, self._input, self.lines.append)

    def _input(self, prompt):
        if not self.answers:
            raise EOFError
        return self.answers.pop(0)

    @property
    def output(self):
        return "\n".join(self.lines)


class ArgParserTests(unittest.TestCase):
    def setUp(self):
        self.parser = ArgParser()

    def test_command_only(self):
        name, args = self.parser.parse_args("LIST")
        self.assertEqual(name, "list")
        self.assertEqual(args.positional, [])

    def test_quotes_and_options(self):
        name, args = self.parser.parse_args('show "Захар Беркут" --full --role=Воїн')
        self.assertEqual(args.positional, ["Захар Беркут"])
        self.assertEqual(args.get("role"), "Воїн")
        self.assertTrue(args.has("full"))

    def test_empty(self):
        self.assertEqual(self.parser.parse_args("   ")[0], "")

    def test_unclosed_quote(self):
        with self.assertRaises(CommandError):
            self.parser.parse_args('show "Мавка')

    def test_empty_option(self):
        with self.assertRaises(CommandError):
            self.parser.parse_args("list --")


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = CharacterService(MemoryRepository())

    def test_find_by_id_name_and_part(self):
        self.assertEqual(self.service.find("1").name, "Мавка")
        self.assertEqual(self.service.find("лукаш").id, 2)
        self.assertEqual(self.service.find("мав").id, 1)

    def test_find_errors(self):
        for query in ("", "99", "Невідомий"):
            with self.assertRaises(CatalogError):
                self.service.find(query)

    def test_find_ambiguous(self):
        self.service.create("Мавка Друга", "Дух")
        with self.assertRaises(CatalogError):
            self.service.find("мавк")

    def test_create_assigns_next_id_and_marks_dirty(self):
        c = self.service.create("  Килина ", "Мати", "опис", "https://a.b/c.png")
        self.assertEqual((c.id, c.name), (3, "Килина"))
        self.assertTrue(self.service.dirty)

    def test_create_validation(self):
        with self.assertRaises(CatalogError):
            self.service.create("", "Роль")
        with self.assertRaises(CatalogError):
            self.service.create("мавка", "Дух")          # дублікат без урахування регістру
        with self.assertRaises(CatalogError):
            self.service.create("Нова", " ")
        with self.assertRaises(CatalogError):
            self.service.create("Нова", "Роль", "", "ftp://x")
        with self.assertRaises(CatalogError):
            self.service.create("x" * 41, "Роль")

    def test_filter_by_role(self):
        self.assertEqual([c.id for c in self.service.all("дух")], [1])

    def test_delete_save_refresh(self):
        self.service.delete("Лукаш")
        self.assertTrue(self.service.dirty)
        self.service.save()
        self.assertFalse(self.service.dirty)
        self.assertEqual(len(self.service._repository.stored), 1)

        self.service.create("Нова", "Роль")
        self.assertEqual(self.service.refresh(), 1)
        self.assertFalse(self.service.dirty)


class JsonRepositoryTests(unittest.TestCase):
    def test_defaults_when_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonCharacterRepository(Path(tmp) / "none.json")
            self.assertGreaterEqual(len(repo.load()), 1)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = JsonCharacterRepository(Path(tmp) / "sub" / "c.json")
            data = [Character(1, "Мавка", "Дух", "опис", "https://a.b/c.png")]
            repo.save(data)
            self.assertEqual(repo.load(), data)
            self.assertFalse((Path(tmp) / "sub" / "c.tmp").exists())

    def test_broken_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text("{ не json", encoding="utf-8")
            with self.assertRaises(CatalogError):
                JsonCharacterRepository(path).load()

    def test_wrong_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text('[{"id": 1}]', encoding="utf-8")
            with self.assertRaises(CatalogError):
                JsonCharacterRepository(path).load()


class CliTests(unittest.TestCase):
    def test_list(self):
        s = Session()
        self.assertTrue(s.cli.exec_command("list"))
        self.assertIn("Мавка", s.output)
        self.assertIn("Всього: 2", s.output)

    def test_list_filter_and_empty(self):
        s = Session()
        s.cli.exec_command("ls --role=Дух")
        self.assertIn("Всього: 1", s.output)
        s.lines.clear()
        s.cli.exec_command("ls --role=Ніхто")
        self.assertIn("список порожній", s.output)

    def test_show_contains_image_link(self):
        s = Session()
        s.cli.exec_command("show Мавка")
        self.assertIn("https://x.io/m.png", s.output)

    def test_show_without_argument(self):
        s = Session()
        self.assertFalse(s.cli.exec_command("show"))
        self.assertIn("Помилка", s.output)

    def test_show_unknown(self):
        s = Session()
        self.assertFalse(s.cli.exec_command("show Nobody"))
        self.assertIn("не знайдено", s.output)

    def test_unknown_command_suggests(self):
        s = Session()
        self.assertFalse(s.cli.exec_command("lst"))
        self.assertIn("'list'", s.output)

    def test_empty_line_is_ok(self):
        self.assertTrue(Session().cli.exec_command("  "))

    def test_create_through_dialog(self):
        s = Session(["Килина", "Мати", "Мама Лукаша", "https://a.b/k.png"])
        self.assertTrue(s.cli.exec_command("create"))
        self.assertEqual(s.service.find("Килина").role, "Мати")
        self.assertTrue(s.service.dirty)

    def test_dialog_asks_again_on_invalid_input(self):
        # порожнє ім'я, дублікат, і лише потім нормальне
        s = Session(["", "мавка", "Килина", "Мати", "", ""])
        self.assertTrue(s.cli.exec_command("new"))
        self.assertIn("уже існує", s.output)
        self.assertIn("обов'язкове", s.output)
        self.assertEqual(s.service.find("Килина").description, "")

    def test_create_with_options_skips_dialog(self):
        s = Session()
        self.assertTrue(s.cli.exec_command('create --name="Мавка 2" --role=Дух --desc=х'))
        self.assertEqual(s.service.find("Мавка 2").description, "х")

    def test_create_with_bad_option_fails(self):
        s = Session()
        self.assertFalse(s.cli.exec_command("create --name=Мавка --role=Дух"))
        self.assertIn("уже існує", s.output)

    def test_create_cancelled(self):
        s = Session([])      # ввід одразу закінчується
        self.assertFalse(s.cli.exec_command("create"))
        self.assertIn("скасовано", s.output)
        self.assertEqual(len(s.service.all()), 2)

    def test_delete_with_confirmation(self):
        s = Session(["т"])
        s.cli.exec_command("delete Лукаш")
        self.assertEqual(len(s.service.all()), 1)

    def test_delete_declined(self):
        s = Session(["н"])
        s.cli.exec_command("delete Лукаш")
        self.assertEqual(len(s.service.all()), 2)
        self.assertIn("Скасовано", s.output)

    def test_delete_yes_flag(self):
        s = Session()
        s.cli.exec_command("rm 1 --yes")
        self.assertEqual([c.id for c in s.service.all()], [2])

    def test_save_command(self):
        s = Session()
        s.cli.exec_command("create --name=Нова --role=Роль")
        s.cli.exec_command("save")
        self.assertEqual(s.repo.saves, 1)
        self.assertEqual(len(s.repo.stored), 3)

    def test_refresh_discards_changes_after_confirm(self):
        s = Session(["т"])
        s.cli.exec_command("create --name=Нова --role=Роль")
        s.cli.exec_command("refresh")
        self.assertEqual(len(s.service.all()), 2)

    def test_refresh_declined_keeps_changes(self):
        s = Session(["н"])
        s.cli.exec_command("create --name=Нова --role=Роль")
        s.cli.exec_command("refresh")
        self.assertEqual(len(s.service.all()), 3)

    def test_help(self):
        s = Session()
        s.cli.exec_command("help")
        for word in ("list", "create", "save", "exit"):
            self.assertIn(word, s.output)
        s.lines.clear()
        self.assertTrue(s.cli.exec_command("help ls"))
        self.assertIn("Використання", s.output)
        self.assertFalse(s.cli.exec_command("help blabla"))

    def test_run_loop_until_exit(self):
        s = Session(["list", "exit"])
        s.cli.run()
        self.assertIn("Всього: 2", s.output)
        self.assertEqual(s.answers, [])

    def test_run_stops_on_eof(self):
        s = Session(["list"])
        s.cli.run()                       # після list ввід закінчується
        self.assertIn("Мавка", s.output)

    def test_exit_offers_to_save(self):
        s = Session(["create --name=Нова --role=Роль", "exit", "т"])
        s.cli.run()
        self.assertEqual(s.repo.saves, 1)

    def test_exit_without_saving(self):
        s = Session(["create --name=Нова --role=Роль", "q", "н"])
        s.cli.run()
        self.assertEqual(s.repo.saves, 0)

    def test_strategy_conflict(self):
        s = Session()
        with self.assertRaises(ValueError):
            s.cli.use_strategy(type(s.cli.strategies[0])(s.service, s.cli))

    def test_duplicate_in_one_strategy(self):
        strategy = CommandStrategy()
        command = Session().cli.find_command("list")
        strategy.register_command(command)
        with self.assertRaises(ValueError):
            strategy.register_command(command)


if __name__ == "__main__":
    unittest.main()
