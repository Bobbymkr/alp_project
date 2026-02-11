# CLI Scripting and Automation

Automate ALP operations using shell scripts and Python.

## Why Script ALP?

- **Batch processing:** Ingest hundreds of documents
- **Scheduled tasks:** Automated backups and maintenance
- **Integration:** Connect ALP to other tools
- **CI/CD:** Automated testing and deployment

## Method 1: Shell Scripts

### Basic Ingestion Script

```bash
#!/bin/bash
# ingest_batch.sh - Batch process all PDFs in a folder

ALP_DIR="/path/to/alp-project"
PDF_SOURCE="$1"

if [ -z "$PDF_SOURCE" ]; then
    echo "Usage: $0 <pdf_folder>"
    exit 1
fi

# Copy PDFs to ALP
cp "$PDF_SOURCE"/*.pdf "$ALP_DIR/data/new_books/"

# Run ingestion (option 1)
cd "$ALP_DIR"
echo "1" | python main.py

echo "✓ Batch ingestion complete"
```

Usage:
```bash
chmod +x ingest_batch.sh
./ingest_batch.sh ~/my_documents/
```

### Automated Backup Script

```bash
#!/bin/bash
# backup_daily.sh - Daily automated backup

ALP_DIR="/path/to/alp-project"
BACKUP_DIR="/backups/alp"
PASSWORD="your-backup-password"
DATE=$(date +%Y%m%d_%H%M%S)

cd "$ALP_DIR"

# Create backup (option 4, with password)
(
echo "4"  # Select backup option
echo "$PASSWORD"  # Enter password
echo "$PASSWORD"  # Confirm password
echo "$BACKUP_DIR"  # Backup location
) | python main.py

# Keep only last 7 backups
ls -t "$BACKUP_DIR"/alp_backup_*.zip | tail -n +8 | xargs -r rm

echo "✓ Daily backup complete: $DATE"
```

Add to crontab:
```bash
# Edit crontab
crontab -e

# Add line for daily 2 AM backup
0 2 * * * /path/to/backup_daily.sh >> /var/log/alp_backup.log 2>&1
```

### Weekly Maintenance Script

```bash
#!/bin/bash
# weekly_maintenance.sh - Full maintenance routine

ALP_DIR="/path/to/alp-project"
LOG_FILE="/var/log/alp_maintenance.log"

cd "$ALP_DIR"

echo "$(date): Starting weekly maintenance" >> "$LOG_FILE"

# Consistency check (option 3)
echo "3" | python main.py >> "$LOG_FILE" 2>&1

# Create backup (option 4)
(
echo "4"
echo "$BACKUP_PASSWORD"
echo "$BACKUP_PASSWORD"
) | python main.py >> "$LOG_FILE" 2>&1

# Show dashboard (option 5) - log stats
echo "5" | python main.py | grep -E "(Documents|Storage|Status)" >> "$LOG_FILE"

echo "$(date): Maintenance complete" >> "$LOG_FILE"
```

## Method 2: Python Scripts

### Using Python API

```python
#!/usr/bin/env python3
# batch_ingest.py - Programmatic ingestion

import os
import sys
import shutil
from pathlib import Path

# Add ALP to path
sys.path.insert(0, '/path/to/alp-project')

from src.ingest import IngestionOrchestrator
from src.utils import load_config, setup_logging_advanced

def ingest_folder(pdf_folder):
    """Ingest all PDFs from a folder."""
    
    # Setup
    config = load_config()
    logger = setup_logging_advanced(config)
    
    # Copy PDFs to ALP
    alp_books_dir = config['paths']['new_books_dir']
    pdf_files = list(Path(pdf_folder).glob('*.pdf'))
    
    print(f"Found {len(pdf_files)} PDFs")
    
    for pdf in pdf_files:
        shutil.copy(pdf, alp_books_dir)
        print(f"Copied: {pdf.name}")
    
    # Run ingestion
    orchestrator = IngestionOrchestrator(config, logger)
    report = orchestrator.process_directory(alp_books_dir)
    
    # Results
    print(f"\n✓ Ingestion complete:")
    print(f"  Files processed: {report.files_processed}")
    print(f"  Chunks created: {report.chunks_created}")
    print(f"  Failed files: {len(report.failed_files)}")
    
    return report

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python batch_ingest.py <pdf_folder>")
        sys.exit(1)
    
    ingest_folder(sys.argv[1])
```

### Automated Chat Script

```python
#!/usr/bin/env python3
# auto_chat.py - Query ALP programmatically

import sys
sys.path.insert(0, '/path/to/alp-project')

from src.chat import create_chat_engine
from src.utils import load_config, setup_logging_advanced

def ask_question(question):
    """Ask a question and get answer."""
    
    config = load_config()
    logger = setup_logging_advanced(config)
    
    # Create and initialize chat engine
    engine = create_chat_engine(config, logger)
    if not engine:
        print("Failed to initialize chat engine")
        return None
    
    # Ask question
    result = engine.ask_question(question)
    
    # Display result
    print(f"Q: {question}")
    print(f"A: {result['answer']}")
    print(f"\nSources:")
    for i, source in enumerate(result['sources'], 1):
        print(f"  {i}. {source['file']} (Page {source['page']})")
    
    return result

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python auto_chat.py 'Your question here'")
        sys.exit(1)
    
    question = " ".join(sys.argv[1:])
    ask_question(question)
```

Usage:
```bash
python auto_chat.py "What is machine learning?"
```

### Batch Question Processing

```python
#!/usr/bin/env python3
# batch_questions.py - Process multiple questions from file

import sys
sys.path.insert(0, '/path/to/alp-project')

from src.chat import create_chat_engine
from src.utils import load_config, setup_logging_advanced
import json

def process_questions(questions_file, output_file):
    """Process questions from file and save results."""
    
    config = load_config()
    logger = setup_logging_advanced(config)
    engine = create_chat_engine(config, logger)
    
    if not engine:
        print("Failed to initialize chat engine")
        return
    
    # Load questions
    with open(questions_file, 'r') as f:
        questions = [line.strip() for line in f if line.strip()]
    
    results = []
    
    print(f"Processing {len(questions)} questions...")
    
    for i, question in enumerate(questions, 1):
        print(f"\n[{i}/{len(questions)}] {question}")
        
        result = engine.ask_question(question)
        
        results.append({
            'question': question,
            'answer': result['answer'],
            'sources': result['sources'],
            'chunks_used': result['chunks_used'],
            'success': result['success']
        })
        
        print(f"✓ Answered ({result['chunks_used']} chunks used)")
    
    # Save results
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n✓ Results saved to {output_file}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python batch_questions.py <questions.txt> <output.json>")
        sys.exit(1)
    
    process_questions(sys.argv[1], sys.argv[2])
```

**questions.txt:**
```
What is machine learning?
How does neural networks work?
What is the difference between supervised and unsupervised learning?
```

Usage:
```bash
python batch_questions.py questions.txt answers.json
```

## Method 3: Integration with External Tools

### Git Hook - Auto-ingest on Commit

```bash
#!/bin/bash
# .git/hooks/post-commit - Auto-ingest docs after git commit

# Check if docs folder changed
if git diff-tree --no-commit-id --name-only -r HEAD | grep -q "^docs/"; then
    echo "📚 Documents changed, updating ALP..."
    
    cd /path/to/alp-project || exit
    
    # Copy new docs
    cp docs/*.pdf data/new_books/
    
    # Run ingestion
    echo "1" | python main.py
    
    echo "✓ ALP knowledge base updated"
fi
```

### Email Integration

```python
#!/usr/bin/env python3
# email_processor.py - Process PDFs from email attachments

import imaplib
import email
import os
import shutil
from pathlib import Path

def process_email_attachments():
    """Download PDF attachments from emails and ingest."""
    
    # Connect to email
    mail = imaplib.IMAP4_SSL('imap.gmail.com')
    mail.login('your-email@gmail.com', 'your-app-password')
    mail.select('inbox')
    
    # Search for emails with PDFs
    _, messages = mail.search(None, 'UNSEEN', 'SUBJECT', '"ALP Document"')
    
    pdf_count = 0
    
    for msg_id in messages[0].split():
        _, msg_data = mail.fetch(msg_id, '(RFC822)')
        email_body = msg_data[0][1]
        email_message = email.message_from_bytes(email_body)
        
        # Process attachments
        for part in email_message.walk():
            if part.get_content_maintype() == 'multipart':
                continue
            if part.get('Content-Disposition') is None:
                continue
            
            filename = part.get_filename()
            if filename and filename.endswith('.pdf'):
                # Save to ALP
                filepath = f"/path/to/alp-project/data/new_books/{filename}"
                with open(filepath, 'wb') as f:
                    f.write(part.get_payload(decode=True))
                pdf_count += 1
                print(f"Downloaded: {filename}")
        
        # Mark as seen
        mail.store(msg_id, '+FLAGS', '\\Seen')
    
    mail.close()
    mail.logout()
    
    if pdf_count > 0:
        print(f"\n📥 Ingesting {pdf_count} PDFs...")
        os.system("cd /path/to/alp-project && echo '1' | python main.py")
    else:
        print("No new PDFs to process")

if __name__ == "__main__":
    process_email_attachments()
```

### Slack Integration

```python
#!/usr/bin/env python3
# slack_bot.py - Query ALP from Slack

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
import sys
sys.path.insert(0, '/path/to/alp-project')

from src.chat import create_chat_engine
from src.utils import load_config, setup_logging_advanced

# Initialize ALP
config = load_config()
logger = setup_logging_advanced(config)
engine = create_chat_engine(config, logger)

# Initialize Slack app
app = App(token="xoxb-your-bot-token")

@app.message(".")
def handle_message(message, say):
    """Respond to messages in channels."""
    question = message['text']
    
    # Skip if it's a command or bot message
    if question.startswith('!') or 'bot_id' in message:
        return
    
    # Query ALP
    result = engine.ask_question(question)
    
    # Format response
    if result['success']:
        response = f"{result['answer']}\n\n_Sources:_"
        for i, source in enumerate(result['sources'][:3], 1):
            response += f"\n{i}. {source['file']}"
    else:
        response = "Sorry, I couldn't find an answer to that question."
    
    say(response)

@app.command("/alp")
def handle_command(ack, command, say):
    """Handle /alp slash command."""
    ack()
    question = command['text']
    
    result = engine.ask_question(question)
    
    if result['success']:
        say(f"Q: {question}\nA: {result['answer']}")
    else:
        say("Could not process your question.")

if __name__ == "__main__":
    handler = SocketModeHandler(app, "xapp-your-app-level-token")
    handler.start()
```

## Best Practices

### 1. Error Handling

Always include error handling:

```python
try:
    result = engine.ask_question(question)
except Exception as e:
    logger.error(f"Error: {e}")
    # Send alert, retry, or fail gracefully
```

### 2. Logging

Log all automation activities:

```python
import logging

logging.basicConfig(
    filename='/var/log/alp_automation.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

logger.info("Starting batch ingestion")
```

### 3. Resource Management

Don't overwhelm the system:

```python
import time

for pdf in pdf_files:
    process_pdf(pdf)
    time.sleep(1)  # Brief pause between files
```

### 4. Notifications

Send notifications on completion:

```python
import requests

def send_notification(message):
    """Send to Slack/Discord/Email."""
    webhook_url = "https://hooks.slack.com/services/..."
    requests.post(webhook_url, json={"text": message})

# After batch processing
send_notification(f"✓ Ingested {count} documents")
```

## Common Automation Patterns

### Pattern 1: Watch Folder

Automatically ingest files dropped into a folder:

```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class PDFHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.src_path.endswith('.pdf'):
            print(f"New PDF detected: {event.src_path}")
            # Trigger ingestion
            os.system(f"cd /path/to/alp && python ingest_single.py '{event.src_path}'")

observer = Observer()
observer.schedule(PDFHandler(), path='/path/to/watch/folder')
observer.start()
```

### Pattern 2: Scheduled Reports

Generate daily usage reports:

```python
#!/usr/bin/env python3
# daily_report.py

import schedule
import time
from datetime import datetime

def generate_report():
    """Generate and email daily report."""
    # Get stats from ALP
    # Generate report
    # Send email
    pass

# Schedule daily at 8 AM
schedule.every().day.at("08:00").do(generate_report)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## Next Steps

👉 [API Integration](../interfaces/api-examples.md) - REST API automation
👉 [Performance Tuning](../configuration/performance.md) - Optimize for batch operations
👉 [Docker Deployment](../deployment/docker-production.md) - Containerized automation
