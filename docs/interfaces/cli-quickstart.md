# CLI Quick Start

Get up and running with ALP's Command-Line Interface (CLI) in 5 minutes.

## What is the CLI?

The CLI is ALP's main interface - a text-based menu system that gives you **full access** to all features without needing a web browser or API client.

**Best for:**
- Power users who prefer terminal
- Scripting and automation
- Server environments
- Quick operations

## 5-Minute Quick Start

### Minute 1: Start ALP

```bash
cd alp-project
python main.py
```

You should see the ALP banner and password prompt.

### Minute 2: Explore the Menu

After entering your password, you'll see the main menu with 9 options.

### Minute 3: Add a Document

Copy a PDF to the folder:
```bash
cp ~/Downloads/document.pdf data/new_books/
```

Then select option 1 "Ingest New Books" from the menu.

### Minute 4: Ask a Question

Select option 2 "Chat with Knowledge Base" and type your question.

### Minute 5: Check Status

Select option 5 "Show Dashboard" to see system status.

## Common CLI Commands

| Command | Purpose | Menu Option |
|---------|---------|-------------|
| `python main.py` | Start ALP | - |
| Copy PDFs to `data/new_books/` | Add documents | 1 |
| Ask questions | Query knowledge | 2 |
| Create backup | Protect data | 4 |
| View dashboard | System status | 5 |
| Exit | Quit ALP | 9 |

## Next Steps

👉 [CLI Complete Guide](cli-guide.md) - All commands explained
👉 [CLI Scripting](cli-scripting.md) - Automation examples
