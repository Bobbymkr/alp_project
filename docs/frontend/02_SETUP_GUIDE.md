# 02 - Setup Guide

## Requirements

You need these tools on your computer:

| Tool | Version | Purpose |
|------|---------|---------|
| Node.js | 18+ | Run JavaScript |
| npm | 9+ | Install packages |
| Python | 3.10+ | Run backend |
| Git | Any | Version control |

## Installation Steps

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd alp_project
```

### Step 2: Install JavaScript Dependencies

You need to install dependencies for both frontend versions.

**Install v0.5.0 dependencies:**
```bash
npm install
```

**Install v2.0.0 dependencies:**
```bash
cd frontend-v2
npm install
cd ..
```

### Step 3: Install Python Dependencies

The backend uses Python. Install it with:

```bash
pip install -e .
```

Or if you use pip with requirements:
```bash
pip install -r requirements.txt
```

### Step 4: Set Up Environment Variables

Create a `.env` file in the project root:

```bash
# API Configuration
API_KEY=your-secret-key-here
API_URL=http://localhost:8000

# Development
NODE_ENV=development
```

**Note:** The API key can be any string you choose for local development.

## Running the Application

You need three terminal windows open.

### Terminal 1: Start the Backend

```bash
alp-api
```

Or manually:
```bash
cd api
python app.py
```

The backend runs on `http://localhost:8000`

**Check if it works:**
Open browser to `http://localhost:8000/docs`

You should see the API documentation.

### Terminal 2: Start v0.5.0 Frontend

```bash
npm run dev
```

The frontend runs on `http://localhost:3000`

**Check if it works:**
Open browser to `http://localhost:3000`

You should see the chat interface.

### Terminal 3: Start v2.0.0 Frontend

```bash
cd frontend-v2
npm run dev
```

The frontend runs on `http://localhost:5173`

**Check if it works:**
Open browser to `http://localhost:5173`

You should see the enhanced chat interface.

## Available Commands

### v0.5.0 Commands (Root Folder)

```bash
# Development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Check TypeScript types
npm run typecheck

# Check code style
npm run lint
```

### v2.0.0 Commands (frontend-v2/)

```bash
# Development server
cd frontend-v2 && npm run dev

# Build for production
cd frontend-v2 && npm run build

# Preview production build
cd frontend-v2 && npm run preview

# Run tests
cd frontend-v2 && npm run test

# Run tests with UI
cd frontend-v2 && npm run test:ui

# Check code style
cd frontend-v2 && npm run lint

# Fix code style
cd frontend-v2 && npm run lint:fix

# Run all validation
cd frontend-v2 && npm run validate
```

### Backend Commands

```bash
# Start API server
alp-api

# Run tests
pytest

# Run tests with coverage
pytest --cov

# Run specific test file
pytest tests/unit/test_file.py
```

## Project Structure After Setup

```
alp_project/
├── api/                    # Backend code
│   ├── app.py
│   ├── security.py
│   └── ...
├── src/                    # v0.5.0 frontend
│   ├── components/
│   ├── core/
│   └── main.ts
├── frontend-v2/            # v2.0.0 frontend
│   ├── src/
│   ├── index.html
│   └── package.json
├── node_modules/           # v0.5.0 packages
├── frontend-v2/node_modules/  # v2.0.0 packages
├── data/                   # Database files
├── documents/              # Uploaded documents
└── .env                    # Your config
```

## Verifying Your Setup

### Test 1: Backend Responds

```bash
curl http://localhost:8000/status
```

Expected result:
```json
{"status": "ok", "version": "0.5.0"}
```

### Test 2: v0.5.0 Frontend Loads

1. Open `http://localhost:3000`
2. You see a chat interface
3. The persona selector shows "Academic", "Executive", "Conversational"

### Test 3: v2.0.0 Frontend Loads

1. Open `http://localhost:5173`
2. You see the enhanced chat interface
3. You see the universal ingest button

### Test 4: Upload Works (v0.5.0)

1. Open `http://localhost:3000`
2. Upload a PDF file
3. Ask a question about the PDF
4. You get an answer

## Common Problems

### Problem: Port Already in Use

**Error:** "Port 3000 is already in use"

**Solution:**
```bash
# Find what is using the port
lsof -i :3000

# Kill the process or use different port
npm run dev -- --port 3001
```

### Problem: Backend Not Found

**Error:** "Cannot connect to backend"

**Solution:**
1. Check if backend is running: `curl http://localhost:8000/status`
2. Check your `.env` file has correct API_URL
3. Check firewall settings

### Problem: npm install Fails

**Error:** Permission denied or package not found

**Solution:**
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules
rm package-lock.json
npm install
```

### Problem: Python Import Error

**Error:** "Module not found" when running backend

**Solution:**
```bash
# Reinstall Python packages
pip install -e . --force-reinstall

# Or use virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e .
```

### Problem: TypeScript Errors

**Error:** Type checking fails

**Solution:**
```bash
# Check TypeScript version
npx tsc --version

# Run type check with details
npm run typecheck
```

## Development Workflow

### Daily Start

1. Open Terminal 1: Start backend (`alp-api`)
2. Open Terminal 2: Start v0.5.0 (`npm run dev`)
3. Open Terminal 3: Start v2.0.0 (`cd frontend-v2 && npm run dev`)
4. Open browser tabs for both frontends
5. Test that both load correctly

### Before Making Changes

1. Create a new git branch
2. Run tests if available
3. Verify current state works

### After Making Changes

1. Test in both v0.5.0 and v2.0.0
2. Run type checker: `npm run typecheck`
3. Run linter: `npm run lint`
4. Commit your changes

## Next Steps

Now that you have the code running, read:

1. **03_COMPONENT_SYSTEM.md** - Learn to build components
2. **06_API_INTEGRATION.md** - Understand backend connection

---

**Last Updated:** 2026-02-09  
**Document Version:** 1.0
