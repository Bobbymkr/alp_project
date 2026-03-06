# ALP Features - Simple Guide

This guide explains all the things ALP (Autonomous Learning Partner) can do. It uses simple words so everyone can understand.

---

## What is ALP?

ALP is a computer program that reads your documents and answers questions about them. It works on your computer. It does not need the internet. It keeps your files safe and private.

---

## Main Features

### 1. Read Documents

ALP can read these file types:

- PDF files (the most common document type)

ALP looks at your documents and remembers what is inside them.

### 2. Answer Questions

You can ask ALP questions about your documents. For example:

- "What is this document about?"
- "List the main topics"
- "Find information about [any topic]"

ALP will find the answer in your documents and tell you where it found the information.

### 3. Smart Document Processing

ALP does not just read words. It understands the meaning:

- Breaks big documents into small parts
- Finds important information
- Remembers where each piece of information came from
- Skips duplicate files (does not read the same file twice)

### 4. Privacy and Safety

ALP keeps your data safe:

- Works without internet (100% offline)
- All files stay on your computer
- Uses encryption to protect backups
- No one else can see your documents
- Password protection available

### 5. Backup System

ALP can make copies of your data:

- Creates backups automatically
- Keeps backups for 7 days
- You can restore old data if something goes wrong
- Backups include all documents and settings

---

## Advanced Features

### 6. Change Brain Models (Phoenix Migration)

ALP uses "brain models" to understand documents. Sometimes you want to use a better brain model.

The Phoenix Migration System helps you do this safely:

- Checks if you need to change the brain model
- Makes a safety backup first
- Changes to the new model automatically
- Keeps all your documents safe
- Shows progress while working
- Can go back to old version if needed

**When to use this:** When you want better answers from ALP by using a smarter brain model.

### 7. Chat with Documents

You can talk to ALP like a friend:

- Ask questions in normal language
- Get answers with page numbers
- See which document the answer came from
- Ask follow-up questions

### 8. Document Management

ALP helps you organize documents:

- Upload new PDF files
- See which files are processed
- See which files failed
- Re-process files that had errors
- Archive old documents

### 9. Course & Video Learning *(NEW)*

ALP can now learn from online video courses and playlists:

- **YouTube Videos/Playlists** — Give ALP a YouTube link. It downloads the video and listens to everything said (using Whisper AI), then stores the knowledge for you to query.
- **Coursera Courses** — Provide your Coursera login cookies file. ALP downloads the full course videos and processes them automatically.
- **Local Video ZIPs** — Pack course videos in a ZIP folder. ALP will unzip, detect modules, and ingest every video in order.
- **Visual Slide Extraction** — ALP also "reads" the screen. It picks out unique slides/frames from the video, so diagrams and code shown on screen are captured too.
- **Organized Knowledge** — All videos from a course are linked together under one parent "Course" entry in the knowledge graph, so questions like "What did Module 2 say about X?" work correctly.

---

### 10. System Health Check

ALP can check if everything is working:

- Checks if the database is healthy
- Checks if the brain model is working
- Checks if there is enough memory
- Shows you a report about the system

### 10. Performance Tuning

ALP can work faster or slower based on your computer:

- Uses GPU if you have a good graphics card
- Falls back to CPU if GPU is not available
- Adjusts speed based on available memory
- Shows performance metrics

---

## How to Use ALP

### Web Interface

ALP has a web page you can use:

1. Open your web browser
2. Go to the ALP web address
3. Upload your PDF files
4. Wait for ALP to read them
5. Ask questions in the chat box

### API (For Developers)

ALP also has an API. This means other programs can talk to ALP:

- Send documents automatically
- Get answers programmatically
- Check system status
- Run maintenance tasks

---

## Configuration Options

You can change how ALP works:

### Brain Model Settings

- Choose which brain model to use
- Set how smart the answers should be
- Choose to use CPU or GPU

### Text Processing Settings

- How big each text piece should be
- How much text should overlap
- Which characters to use for breaking text

### Backup Settings

- How often to make backups
- How long to keep old backups
- Where to save backup files

### Security Settings

- Enable or disable passwords
- Set API keys
- Configure rate limiting

---

## Safety Features

ALP has many safety features:

1. **Read-Only Mode** - During migration, ALP only answers questions. It does not change anything.

2. **Automatic Backups** - Before making big changes, ALP saves a copy of everything.

3. **Validation** - After changes, ALP checks that everything still works correctly.

4. **Rollback** - If something goes wrong, you can go back to the old version.

5. **Error Handling** - If one document has a problem, ALP continues with the others.

---

## Maintenance Tools

ALP includes tools to keep it healthy:

- **Audit** - Check if the database has any problems
- **Backup** - Make a manual backup
- **Restore** - Bring back old files
- **Health Check** - See if everything is working
- **Failed Document Review** - See which files had errors

---

## Who Can Use ALP?

ALP is good for:

- Students who want to study documents
- Researchers who need to analyze papers
- Businesses that want to search internal documents
- Anyone who wants to keep their documents private

---

## System Requirements

To run ALP, you need:

- Computer with Windows, Mac, or Linux
- Python 3.8 or newer
- At least 8GB of memory (16GB is better)
- Optional: NVIDIA graphics card for faster processing

---

## Summary

ALP is a smart document reader that:

- Reads your PDFs
- Answers questions about them
- Keeps everything private and safe
- Can upgrade to better brain models
- Has many safety features
- Is easy to use

All your documents stay on your computer. No internet needed. No data sharing.

---

## Getting Help

If you need help:

1. Check the README.md file
2. Look at the documentation in the docs folder
3. Read the Migration System guide if upgrading
4. Check the API documentation for technical details

---

*Last updated: February 2026*
