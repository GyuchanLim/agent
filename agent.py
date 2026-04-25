#!/usr/bin/env python3
"""
A code-editing agent using Claude — based on https://ampcode.com/notes/how-to-build-an-agent
"""

import json
import sys
from pathlib import Path

import anthropic
from anthropic import beta_tool

client = anthropic.Anthropic()
MODEL = "claude-opus-4-6"


# ── Tools ─────────────────────────────────────────────────────────────────────

@beta_tool
def read_file(path: str) -> str:
    """Read the contents of a file at the given path.

    Args:
        path: Relative or absolute path to the file to read.
    """
    try:
        return Path(path).read_text()
    except Exception as e:
        return f"Error: {e}"


@beta_tool
def list_files(path: str = ".") -> str:
    """List files and directories at the given path. Directories end with '/'.

    Args:
        path: Directory path to list. Defaults to current directory.
    """
    try:
        entries = [e.name + "/" if e.is_dir() else e.name for e in sorted(Path(path).iterdir())]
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
            return "OK"
        content = p.read_text()
        if old_str not in content:
            return f"Error: old_str not found in {path}"
        p.write_text(content.replace(old_str, new_str, 1))
        return "OK"
    except Exception as e:
        return f"Error: {e}"


TOOLS = [read_file, list_files, edit_file]


# ── Agent loop ─────────────────────────────────────────────────────────────────

def run_agent(user_msg: str, messages: list) -> list:
    messages.append({"role": "user", "content": user_msg})

    runner = client.beta.messages.tool_runner(
        model=MODEL,
        max_tokens=4096,
        tools=TOOLS,
        messages=messages,
    )

    for message in runner:
        messages.append({"role": "assistant", "content": message.content})
        for block in message.content:
            if block.type == "text" and block.text:
                print(f"\nAssistant: {block.text}")
            elif block.type == "tool_use":
                print(f"\n[Tool] {block.name}({json.dumps(block.input)})")

    return messages


def main():
    print("Code-editing agent (type 'exit' to quit)\n")
    messages = []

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

        messages = run_agent(user_input, messages)


if __name__ == "__main__":
    main()
