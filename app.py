"""Збирає все докупи. Тут єдине місце, де CLI зустрічається з ядром."""

from cli.cli import CLI
from cli.renderers import CharacterListRenderer, CharacterRenderer
from cli.strategies import ActionStrategy, InfoStrategy, InfraStrategy, SessionStrategy
from core.character import Character, CharacterList
from core.service import CharacterService


def build_cli(service: CharacterService, input_fn=input, output=print) -> CLI:
    cli = CLI(input_fn=input_fn, output=output)

    cli.register_renderer(Character, CharacterRenderer())
    cli.register_renderer(CharacterList, CharacterListRenderer())

    cli.use_strategy(InfoStrategy(service, cli))
    cli.use_strategy(ActionStrategy(service, cli))
    cli.use_strategy(InfraStrategy(service, cli))
    cli.use_strategy(SessionStrategy(service, cli))
    return cli
