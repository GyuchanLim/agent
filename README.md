# Code-Editing Agent

An interactive code-editing agent powered by Claude. It can read files, list directories, and make targeted edits — all driven by natural language.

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

# Optionally cap total token spend per session
python agent.py --token-limit 50000
```

You'll get an interactive prompt. Type your request and the agent will use its tools to fulfill it. Type `exit` or `quit` to stop.

### Example session

```
Code-editing agent (token limit: none) — type 'exit' to quit

You: list the files in the current directory
[Tool] list_files({"path": "."})
Assistant: The current directory contains: agent.py, README.md, ...

You: read agent.py
[Tool] read_file({"path": "agent.py"})
Assistant: Here's the content of agent.py: ...

You: exit
Goodbye!
```

## Tools available to the agent

| Tool | Description |
|------|-------------|
| `read_file` | Read the contents of a file |
| `list_files` | List files and directories at a path |
| `edit_file` | Replace text in a file, or create a new file |
| `clear_cache` | Reset the conversation history, starting fresh |
