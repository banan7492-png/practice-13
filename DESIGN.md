# Дизайн-документ: Каталог персонажів (консольний інтерфейс)

## 1. Призначення

Додаток «Каталог персонажів» (тема 1) зберігає список персонажів і дозволяє
працювати з ним з консолі. У цій частині реалізовано **командний інтерфейс (CLI)**.
Ядро та шар даних поки що мінімальні: цього достатньо, щоб CLI був робочим.

Що вміє CLI:

- виводити список персонажів, з фільтром за роллю;
- показувати детальну інформацію про персонажа разом із посиланням на його графіку;
- створювати персонажа через діалог або одним рядком з опціями;
- видаляти персонажа;
- зберігати зміни у файл і перечитувати їх зі сховища.

## 2. Архітектура

Додаток поділено на три шари. Залежності йдуть тільки в один бік:
`cli -> core <- data`. Ядро нічого не знає ні про консоль, ні про файли.

```mermaid
flowchart LR
    subgraph presentation [Шар представлення]
        CLI[cli/]
        GUI[GUI - у планах]
    end
    subgraph business [Шар бізнес-логіки]
        CORE[core/]
    end
    subgraph persistence [Шар постійності]
        DATA[data/]
    end
    CLI --> CORE
    GUI -.-> CORE
    DATA --> CORE
```

| Пакет   | Відповідальність                                                         |
|---------|--------------------------------------------------------------------------|
| `core/` | Модель `Character`, `CharacterService` (правила й валідація), інтерфейси `CharacterRepository`, `Renderable`, `Renderer` |
| `data/` | `JsonCharacterRepository` - зберігання в JSON-файлі                       |
| `cli/`  | Усе, що стосується консолі: парсинг команд, команди, стратегії, рендерери, діалоги |
| `app.py`| Збирає CLI, рендерери й стратегії докупи (composition root)              |
| `main.py` | Точка входу: розбирає аргументи запуску, обирає режим                   |

Інтерфейс сховища (`CharacterRepository`) оголошено в `core/`, а реалізація лежить у `data/`.
Так ядро диктує, що йому потрібно, а не залежить від деталей зберігання.

## 3. Командний інтерфейс

### 3.1 Діаграма класів

```mermaid
classDiagram
    class CLI {
        +use_strategy(strategy)
        +register_renderer(type, renderer)
        +display(renderable)
        +exec_command(raw) bool
        +run()
        +stop()
    }
    class ArgParser {
        +parse_args(raw) (name, Args)
    }
    class Args {
        +positional
        +options
        +get(name)
        +has(name)
        +text()
    }
    class CommandStrategy {
        +register_command(command)
        +get_command_selectors()
        +exec_command(selector, args)
    }
    class Command {
        <<abstract>>
        +name
        +aliases
        +description
        +usage
        +execute(args)*
    }
    class Renderable {
        <<abstract>>
        +use_renderer(renderer)
        +render(renderer)
    }
    class Renderer {
        <<abstract>>
        +render(item)*
    }
    class Dialog {
        +ask(question)
        +confirm(question)
    }

    CLI *-- ArgParser
    CLI *-- Dialog
    CLI o-- "*" CommandStrategy
    CLI o-- "*" Renderer
    CommandStrategy o-- "*" Command
    Command ..> Args
    CommandStrategy <|-- InfoStrategy
    CommandStrategy <|-- ActionStrategy
    CommandStrategy <|-- InfraStrategy
    CommandStrategy <|-- SessionStrategy
    Command <|-- ListCommand
    Command <|-- ShowCommand
    Command <|-- CreateCommand
    Command <|-- DeleteCommand
    Command <|-- SaveCommand
    Command <|-- RefreshCommand
    Command <|-- HelpCommand
    Command <|-- ExitCommand
    Renderable <|-- Character
    Renderable <|-- CharacterList
    Renderer <|-- CharacterRenderer
    Renderer <|-- CharacterListRenderer
    Renderable o-- Renderer
```

### 3.2 Обраний варіант відображення даних

З двох запропонованих у методичці варіантів обрано **другий**: інтерфейс `Renderable`
оголошено в ядрі, а `Renderer` реалізує CLI. Причини:

- ядро не залежить від консолі, а значить, той самий `Character` можна показати і в GUI,
  просто підставивши інший `Renderer`;
- як саме виглядає персонаж у консолі (кольори, таблиця) - це справа шару представлення;
- ціна цього рішення: класи ядра мусять наслідувати `Renderable`. Тут це прийнятно,
  бо вся модель невелика.

Рендерер для типу підбирається за класом об'єкта (з урахуванням наслідування) у реєстрі `CLI`.

### 3.3 Патерни

| Патерн    | Де застосовано                                                                  |
|-----------|---------------------------------------------------------------------------------|
| Facade    | `CLI` - єдина точка входу для зовнішнього коду                                  |
| Strategy  | `CommandStrategy` - групи команд, якими параметризується `CLI`; `Renderer` - спосіб виводу |
| Command   | Кожна команда - окремий клас із методом `execute`, а не лямбда                  |
| Dependency Inversion | `CharacterRepository` і `Renderer` оголошені в ядрі, реалізовані зовні |
| Dependency Injection | Ввід і вивід (`input_fn`, `output`) передаються в `CLI` ззовні, тому в тестах консоль підміняється |

### 3.4 Як виконується команда

1. `CLI.exec_command("show Мавка")` передає рядок в `ArgParser`.
2. `ArgParser` розбирає його (`shlex`, тому лапки працюють) на назву команди та `Args`.
3. `CLI` шукає стратегію, яка знає цю назву. Якщо не знайшов - підказує схожу (`difflib`).
4. Стратегія викликає `Command.execute(args)`.
5. Команда працює з `CharacterService` і передає результат у `CLI.display(...)`.
6. `display` підбирає `Renderer` і друкує результат.

Помилки користувача (`CommandError`) і помилки бізнес-логіки (`CatalogError`) ловить `CLI`
і показує як повідомлення, а не як трасування стека.

### 3.5 Категорії команд

| Стратегія         | Категорія           | Команди                       |
|-------------------|---------------------|-------------------------------|
| `InfoStrategy`    | Вивід інформації    | `list`, `show`                |
| `ActionStrategy`  | Трансформативні дії | `create`, `delete`            |
| `InfraStrategy`   | Інфраструктурні дії | `save`, `refresh`             |
| `SessionStrategy` | Службові            | `help`, `exit`                |

Скорочення: `ls`, `info`, `new`, `rm`, `reload`, `?`, `quit`, `q`.

### 3.6 Режими запуску

- **Через аргументи:** `python main.py show Мавка` - виконується одна команда, код виходу `0` або `1`.
- **Через діалог:** `python main.py` - інтерактивний цикл із запрошенням `catalog>`.

## 4. Збереження даних

Персонажі лежать у `storage/characters.json`. Якщо файлу ще немає, повертається набір
тестових персонажів (заглушка). Запис іде через тимчасовий файл, який потім перейменовується,
щоб збій під час запису не зіпсував старі дані.

`CharacterService` має прапорець `dirty` (є незбережені зміни). Через нього `exit` пропонує
зберегти, а `refresh` попереджає, що зміни зникнуть.

## 5. Як додати нову команду

1. Написати клас-нащадок `Command` (назва, опис, `execute`).
2. Зареєструвати його в потрібній стратегії через `register_command`.
3. Якщо треба показувати новий тип даних - реалізувати `Renderer` і додати його
   в `app.py` через `register_renderer`.

`CLI` змінювати не потрібно.

## 6. Тестування

Тести лежать у `tests/` (`python -m unittest`). Вони покривають парсер, сервіс, JSON-сховище
і повні сценарії CLI (діалоги, помилки, збереження, вихід). Консоль у них підмінена
списком заготовлених відповідей, а сховище - об'єктом у пам'яті.

## 7. Обмеження та плани

- Тема 2 (текстова гра) у цій частині не реалізована, але для неї достатньо додати нову стратегію.
- Посилання на графіку лише виводиться, зображення не завантажується.
- Графічний інтерфейс (GUI) використає те саме ядро.
