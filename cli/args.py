import shlex
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from cli.errors import CommandError


@dataclass
class Args:
    """Розібрані аргументи команди: позиційні та опції виду --ключ=значення."""
    positional: List[str] = field(default_factory=list)
    options: Dict[str, str] = field(default_factory=dict)

    def get(self, name: str, default: Optional[str] = None) -> Optional[str]:
        return self.options.get(name, default)

    def has(self, name: str) -> bool:
        return name in self.options

    def text(self) -> str:
        """Усі позиційні аргументи, склеєні в один рядок (зручно для імен)."""
        return " ".join(self.positional)


class ArgParser:
    def parse_args(self, raw: str) -> Tuple[str, Args]:
        """'show "Захар Беркут" --full' -> ('show', Args(...))"""
        try:
            tokens = shlex.split(raw)
        except ValueError:
            raise CommandError("Незакриті лапки в команді")

        if not tokens:
            return "", Args()

        args = Args()
        for token in tokens[1:]:
            if token.startswith("--"):
                key, sep, value = token[2:].partition("=")
                if not key:
                    raise CommandError("Порожня назва опції: '--'")
                args.options[key.lower()] = value if sep else "true"
            else:
                args.positional.append(token)
        return tokens[0].lower(), args
