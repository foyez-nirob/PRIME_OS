"""Command-line string tokenizer and parser for PRIME OS Shell."""

import shlex
from typing import Optional, List, Dict
from core.shell.models import ParsedCommand


def parse_command_line(raw: str) -> Optional[ParsedCommand]:
    """Parse a raw terminal input string into a structured ParsedCommand.

    Features:
    - Safe handling of empty or whitespace-only input (returns None)
    - Full quotation support (single and double quotes, preserving spaces in file paths)
    - Case-insensitive command names
    - Extraction of positional arguments, `--key value` / `-k value` options, and `-f` flags
    """
    cleaned = raw.strip()
    if not cleaned:
        return None

    try:
        tokens = shlex.split(cleaned)
    except ValueError as e:
        raise ValueError(f"Syntax error in command line: {e}")

    if not tokens:
        return None

    cmd_name = tokens[0].lower()
    args: List[str] = []
    options: Dict[str, str] = {}
    flags: List[str] = []

    i = 1
    n = len(tokens)
    while i < n:
        tok = tokens[i]
        if tok.startswith("--"):
            # Option with format --key or --key=value
            if "=" in tok:
                key, val = tok[2:].split("=", 1)
                options[key.lower()] = val
            elif i + 1 < n and not tokens[i + 1].startswith("-"):
                key = tok[2:].lower()
                val = tokens[i + 1]
                options[key] = val
                i += 1
            else:
                # Standalone long flag
                flags.append(tok[2:].lower())
        elif tok.startswith("-") and len(tok) > 1 and not tok[1:].isdigit():
            # Short flag or option e.g. -n browser or -r
            if i + 1 < n and not tokens[i + 1].startswith("-"):
                key = tok[1:].lower()
                val = tokens[i + 1]
                options[key] = val
                i += 1
            else:
                flags.append(tok[1:].lower())
        else:
            args.append(tok)
        i += 1

    return ParsedCommand(
        raw_line=cleaned,
        name=cmd_name,
        args=args,
        options=options,
        flags=flags,
    )
