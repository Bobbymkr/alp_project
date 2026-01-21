# ALP Frontend

Modern, privacy-first web interface for the ALP (Autonomous Learning Partner) RAG system.

## 🚀 Quick Start

```bash
# Using Modern Development Server (Recommended)
python serve.py

# Using Traditional HTTP Server
python -m http.server 3000

# Using npm scripts
npm run dev
```

Visit http://localhost:3000 to access the interface.

## 📋 Features

- **🎨 Modern UI**: Clean, responsive design with gradient backgrounds
- **⚡ Real-time Chat**: Interactive RAG-powered conversations  
- **📊 System Status**: Monitor document count, model status, and system health
- **🔒 Secure**: API key authentication and secure communication
- **📱 Responsive**: Works on desktop, tablet, and mobile devices
- **🔄 Hot Reload**: Development server with automatic refresh

## 🛠 Development

### Development Commands

```bash
# Start development server with hot reload
python serve.py

# Custom port
python serve.py --port 8080

# Without auto-opening browser  
python serve.py --no-browser

# Validate HTML
npm run validate

# Run basic checks
npm run test
```

### Quick Start Options

**Option 1: Open Directly**
```bash
# Double-click the file or use your browser's File > Open
open index.html  # On Mac
start index.html  # On Windows
```

**Option 2: Traditional Python Server**
```bash
python -m http.server 3000
# Open http://localhost:3000 in your browser
```

**Option 3: Node.js (if available)**
```bash
npx serve .
# Open http://localhost:3000 in your browser
```

### Option 2: Use Local Server (Recommended)
For better experience, serve the frontend with a local server:

**Using Python:**
```bash
cd frontend
python -m http.server 3000
# Open http://localhost:3000 in your browser
```

**Using Node.js (if available):**
```bash
cd frontend
npx serve .
# Open http://localhost:3000 in your browser
```

## 🔧 Configuration

### API URL
By default, the frontend connects to `http://localhost:8000`.

To connect to a different server (e.g., College A100):
1. Open the webpage
2. Scroll to "API Configuration" section
3. Enter your server URL (e.g., `http://192.168.1.100:8000`)
4. Click "Check" to verify connection

## ✅ Features

- **Question Input**: Type your question and press Ctrl+Enter or click "Ask"
- **Status Indicator**: Shows if API is online and document count
- **Source Citations**: Displays which documents/pages were used
- **Loading Animation**: Clear feedback during processing
- **Error Handling**: User-friendly error messages

## 🔒 Security Notes

### VULNERABILITY 1: THE "DISCONNECTED" STATE
Ensure your API URL is correct:
- Use correct IP address (not just `localhost` if accessing from different machine)
- Ensure firewall allows port 8000
- Check that backend is running

### VULNERABILITY 2: THE "HARDLINKED" API PATH
When deploying, update the API URL in the HTML:
- Don't hardcode `http://localhost:8000` for production
- Use environment variables or config file
- For production, use HTTPS and domain name

## 📊 Requirements

- Modern web browser (Chrome, Firefox, Safari, Edge)
- API server running on port 8000 (or configured port)
- Network connectivity to API server

## 🐛 Troubleshooting

### "Cannot connect to API"
1. Check that `api/app.py` is running:
   ```bash
   uvicorn api.app:app --host 0.0.0.0 --port 8000
   ```
2. Verify API URL in browser matches server
3. Check firewall settings on server
4. Try using `http://127.0.0.1:8000` instead of `localhost`

### "Loading..." Never Stops
1. Check server logs for errors
2. Verify ChromaDB has documents
3. May be processing large document (wait 30-60 seconds on CPU)

### No Sources Shown
1. This is normal if no relevant documents found
2. Try asking a different question
3. Ensure documents are ingested

## 🎯 Tips

- Press **Ctrl+Enter** to submit questions quickly
- Clear the input between questions with "Clear" button
- Check status indicator before asking questions
- Use specific questions for better results

## 📱 Responsive Design

The interface is responsive and works on:
- Desktop browsers
- Tablets
- Mobile phones

## 🌐 Network Access

### From Laptop to Server
If accessing from a different machine:
1. Find server IP: `ip addr show` (Linux) or `ipconfig` (Windows)
2. Enter IP in API Configuration: `http://SERVER_IP:8000`
3. Ensure server firewall allows connections

### From Phone to Server
Same as above, but use phone browser to access IP.

## 🔧 Advanced Configuration

### Change API URL Permanently
Edit `frontend/index.html` line:
```javascript
let API_URL = 'http://YOUR_SERVER_IP:8000';
```

### Change Port
If backend runs on different port, update:
```javascript
let API_URL = 'http://localhost:YOUR_PORT';
```

## 📝 Version
- Version: 1.0 (Week 12)
- Backend: FastAPI 0.x
- Frontend: Vanilla HTML/JS (React-compatible structure)

## 🆘 Support

For issues:
1. Check API status at `http://YOUR_API:8000/status`
2. Review backend logs
3. Consult main USER_GUIDE.md

---

**Enjoy using ALP Web Interface!** 🚀
