# Code-Editing Agent

An interactive code-editing agent powered by Claude. It can read files, search codebases, list directories, and make targeted edits — all driven by natural language.

Based on [How to Build an Agent](https://ampcode.com/notes/how-to-build-an-agent).

## Requirements

- Python 3.12+
- An [Anthropic API key](https://console.anthropic.com/)

## Setup

```bash
# Clone and enter the repo
git clone <repo-url>
cd agent

# Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install anthropic
```

## Running

```bash
# Set your Anthropic API key
export ANTHROPIC_API_KEY=your_key_here

# Run the agent
python agent.py

# Override the model
python agent.py --model claude-opus-4-7

# Cap total token spend per session
python agent.py --token-limit 50000

# Show help
python agent.py --help
```

You'll get an interactive prompt. Type your request and the agent will use its tools to fulfill it.

### REPL commands

| Command | Description |
|---------|-------------|
| `exit` / `quit` | Exit the agent |
| `/reset` | Clear conversation history and token counter |

### Example session

```
Code-editing agent (model: claude-haiku-4-5-20251001, token limit: none) — type 'exit' to quit

You: search for def run_agent
[Tool] search_files({"pattern": "def run_agent"})
  → 1 match(es) for 'def run_agent'
Assistant: Found it in agent.py at line 143.

You: read agent.py
[Tool] read_file({"path": "agent.py"})
  → 265 lines from agent.py
Assistant: Here's the content of agent.py: ...

[Tokens] 1,234 this turn | 1,234 session total

You: /reset
[History and token counter cleared]

You: exit
Goodbye!
```

## Tools available to the agent

| Tool | Description |
|------|-------------|
| `read_file` | Read a file; pass `max_lines` to limit context usage |
| `list_files` | List files and directories at a path |
| `edit_file` | Replace text in a file, or create a new file |
| `search_files` | Search for text across files recursively (skips `.git`, `venv`, etc.) |
| `clear_cache` | Reset conversation history (model-initiated) |
