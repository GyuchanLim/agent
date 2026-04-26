#!/usr/bin/env python3
"""
A code-editing agent using Claude — based on https://ampcode.com/notes/how-to-build-an-agent
"""

import json
import os
import sys
from pathlib import Path

import anthropic
from anthropic import beta_tool

_api_key = os.environ.get("ANTHROPIC_API_KEY")
if not _api_key:
    print("Error: ANTHROPIC_API_KEY environment variable is not set.", file=sys.stderr)
    sys.exit(1)

client = anthropic.Anthropic(api_key=_api_key)
MODEL = "claude-haiku-4-5-20251001"

SYSTEM = (
    "You are a code-editing agent. You can read files, list directories, and edit files. "
    "When asked to make changes, prefer small, targeted edits. "
    "Always verify your changes make sense before returning."
)


# ── Tools ─────────────────────────────────────────────────────────────────────


@beta_tool
def read_file(path: str, max_lines: int = 0) -> str:
    """Read the contents of a file at the given path.

    Args:
        path: Relative or absolute path to the file to read.
        max_lines: Maximum lines to return. 0 means read the whole file.
    """
    try:
        text = Path(path).read_text()
        lines = text.splitlines()
        if max_lines > 0 and len(lines) > max_lines:
            text = "\n".join(lines[:max_lines]) + f"\n... ({len(lines) - max_lines} more lines truncated)"
        print(f"  → {len(lines)} lines from {path}")
        return text
    except Exception as e:
        return f"Error: {e}"


@beta_tool
def list_files(path: str = ".") -> str:
    """List files and directories at the given path. Directories end with '/'.

    Args:
        path: Directory path to list. Defaults to current directory.
    """
    try:
        entries = [
            e.name + "/" if e.is_dir() else e.name for e in sorted(Path(path).iterdir())
        ]
        print(f"  → {len(entries)} entries in {path}")
        return json.dumps(entries)
    except Exception as e:
        return f"Error: {e}"


@beta_tool
def edit_file(path: str, old_str: str, new_str: str) -> str:
    """Make edits to a text file by replacing old_str with new_str.
    Creates the file (and any parent directories) if old_str is empty.
    Returns 'OK' on success.

    Args:
        path: Path to the file to edit.
        old_str: Text to replace. Empty string means create/overwrite.
        new_str: Replacement text.
    """
    try:
        p = Path(path)
        if old_str == "":
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(new_str)
            print(f"  → created {path}")
            return "OK"
        content = p.read_text()
        if old_str not in content:
            return f"Error: old_str not found in {path}"
        p.write_text(content.replace(old_str, new_str, 1))
        print(f"  → edited {path}")
        return "OK"
    except Exception as e:
        return f"Error: {e}"


messages: list = []
_session_tokens: int = 0


@beta_tool
def clear_cache() -> str:
    """Clear the agent's conversation history, starting fresh."""
    messages.clear()
    return "Cache cleared."


@beta_tool
def search_files(pattern: str, path: str = ".") -> str:
    """Search for a text pattern across files recursively.

    Args:
        pattern: Text to search for (case-sensitive substring match).
        path: Root directory to search in. Defaults to current directory.
    """
    _SKIP_DIRS = {".git", "venv", ".venv", "__pycache__", "node_modules", ".mypy_cache", ".ruff_cache"}

    try:
        results = []
        for p in sorted(Path(path).rglob("*")):
            if any(part in _SKIP_DIRS for part in p.parts):
                continue
            if not p.is_file():
                continue
            try:
                for i, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
                    if pattern in line:
                        results.append(f"{p}:{i}: {line.rstrip()}")
            except Exception:
                continue
        if not results:
            return "No matches found."
        out = "\n".join(results[:100])
        if len(results) > 100:
            out += f"\n... ({len(results) - 100} more matches truncated)"
        print(f"  → {len(results)} match(es) for '{pattern}'")
        return out
    except Exception as e:
        return f"Error: {e}"


TOOLS = [read_file, list_files, edit_file, clear_cache, search_files]


# ── Agent loop ─────────────────────────────────────────────────────────────────


def run_agent(
    user_msg: str, messages: list, token_limit: int | None = None, model: str = MODEL
) -> list:
    messages.append({"role": "user", "content": user_msg})

    max_tokens = 4096
    if token_limit is not None:
        token_count = client.beta.messages.count_tokens(
            model=model,
            tools=[t.to_dict() for t in TOOLS],
            messages=messages,
        )
        input_tokens = token_count.input_tokens
        if input_tokens >= token_limit:
            print(
                f"\n[Spend guard] Input alone ({input_tokens} tokens) meets or exceeds limit ({token_limit}). Aborting."
            )
            messages.pop()
            return messages
        max_tokens = min(max_tokens, token_limit - input_tokens)

    runner = client.beta.messages.tool_runner(
        model=model,
        max_tokens=max_tokens,
        system=SYSTEM,
        tools=TOOLS,
        messages=messages,
    )

    tokens_used = 0
    for message in runner:
        tokens_used += message.usage.input_tokens + message.usage.output_tokens
        messages.append({"role": "assistant", "content": message.content})
        for block in message.content:
            if block.type == "text" and block.text:
                print(f"\nAssistant: {block.text}")
            elif block.type == "tool_use":
                print(f"\n[Tool] {block.name}({json.dumps(block.input)})")

        if token_limit is not None and tokens_used > token_limit:
            messages.pop()
            print(
                f"\n[Spend guard] Token limit {token_limit} exceeded ({tokens_used} used). Stopping."
            )
            break

    global _session_tokens
    _session_tokens += tokens_used
    print(f"\n[Tokens] {tokens_used:,} this turn | {_session_tokens:,} session total")
    return messages


USAGE = """\
Usage: agent.py [OPTIONS]

Options:
  --model MODEL         Model ID to use (default: {model})
  --token-limit N       Stop if token spend exceeds N per session
  --help                Show this message and exit

REPL commands:
  /reset                Clear conversation history and token counter
  exit / quit           Exit the agent

Tools available to the model:
  read_file             Read a file (supports max_lines)
  list_files            List directory contents
  edit_file             Edit or create a file
  search_files          Search for text across files recursively
  clear_cache           Clear conversation history (model-initiated)
""".format(model=MODEL)


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(USAGE)
        sys.exit(0)

    token_limit = None
    if "--token-limit" in sys.argv:
        idx = sys.argv.index("--token-limit")
        try:
            token_limit = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            print("Error: --token-limit requires an integer argument.", file=sys.stderr)
            sys.exit(1)

    model = MODEL
    if "--model" in sys.argv:
        idx = sys.argv.index("--model")
        try:
            model = sys.argv[idx + 1]
        except IndexError:
            print("Error: --model requires a model ID argument.", file=sys.stderr)
            sys.exit(1)

    print(
        f"Code-editing agent (model: {model}, token limit: {token_limit or 'none'}) — type 'exit' to quit\n"
    )

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            sys.exit(0)

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if user_input == "/reset":
            global _session_tokens
            messages.clear()
            _session_tokens = 0
            print("[History and token counter cleared]")
            continue

        run_agent(user_input, messages, token_limit=token_limit, model=model)


if __name__ == "__main__":
    main()
