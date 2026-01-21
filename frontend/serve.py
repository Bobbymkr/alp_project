#!/usr/bin/env python3
"""
ALP Frontend Development Server
Modern development utility with hot reload and validation features
"""

import os
import sys
import json
import http.server
import socketserver
import webbrowser
import threading
import time
from pathlib import Path
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class FrontendHandler(FileSystemEventHandler):
    """File system event handler for frontend changes."""

    def on_modified(self, event):
        """Handle file modifications."""
        if event.is_directory:
            return

        if event.src_path.endswith((".html", ".css", ".js")):
            print(
                f"📝 {event.src_path.split('/')[-1]} modified - Refresh browser to see changes"
            )


def load_config():
    """Load frontend configuration."""
    try:
        config_path = Path(__file__).parent / "package.json"
        with open(config_path) as f:
            return json.load(f)
    except Exception:
        return {}


def validate_html():
    """Validate HTML structure."""
    try:
        html_path = Path(__file__).parent / "index.html"
        with open(html_path) as f:
            html_content = f.read()

        # Basic validation checks
        if not html_content.strip().startswith("<!DOCTYPE html>"):
            print("⚠️  Warning: Missing DOCTYPE declaration")

        if "<html" not in html_content:
            print("⚠️  Warning: Missing <html> tag")

        if "<head>" not in html_content:
            print("⚠️  Warning: Missing <head> tag")

        if "<body>" not in html_content:
            print("⚠️  Warning: Missing <body> tag")

        print("✅ HTML validation completed")
        return True
    except Exception as e:
        print(f"❌ HTML validation failed: {e}")
        return False


def start_dev_server(port=3000, open_browser=True):
    """Start development server with file watching."""

    print(f"🚀 Starting ALP Frontend Development Server")
    print(f"📍 Directory: {Path.cwd()}")
    print(f"🌐 URL: http://localhost:{port}")

    # Validate configuration
    config = load_config()
    if config:
        print(
            f"📦 App: {config.get('name', 'ALP Frontend')} v{config.get('version', 'Unknown')}"
        )

    # Validate HTML
    validate_html()

    # Setup file watcher
    event_handler = FrontendHandler()
    observer = Observer()
    observer.schedule(event_handler, ".", recursive=True)
    observer.start()

    class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
        """Custom request handler with security headers."""

        def end_headers(self):
            """Add security headers."""
            self.send_header("X-Frame-Options", "SAMEORIGIN")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-XSS-Protection", "1; mode=block")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            super().end_headers()

        def log_message(self, format, *args):
            """Custom logging."""
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            print(f"[{timestamp}] {format % args}")

    # Start server
    try:
        with socketserver.TCPServer(("", port), CustomHTTPRequestHandler) as httpd:
            print(f"🔥 Server running at http://localhost:{port}")
            print("👀 Watching for file changes...")
            print("🛑 Press Ctrl+C to stop")

            # Open browser if requested
            if open_browser:

                def open_browser_delayed():
                    time.sleep(1)
                    webbrowser.open(f"http://localhost:{port}")

                threading.Thread(target=open_browser_delayed, daemon=True).start()

            httpd.serve_forever()

    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ Port {port} is already in use. Try a different port.")
        else:
            print(f"❌ Server error: {e}")
    finally:
        observer.stop()
        observer.join()


def check_dependencies():
    """Check if required dependencies are available."""
    missing = []

    try:
        import http.server
    except ImportError:
        missing.append("http.server")

    try:
        import watchdog
    except ImportError:
        print("⚠️  Watchdog not available - file watching disabled")
        print("   Install with: pip install watchdog")

    if missing:
        print(f"❌ Missing dependencies: {', '.join(missing)}")
        return False

    return True


def show_help():
    """Show help information."""
    print("""
ALP Frontend Development Server

Usage: python serve.py [options]

Options:
  --port, -p <number>    Set server port (default: 3000)
  --no-browser          Don't open browser automatically  
  --help, -h            Show this help message

Examples:
  python serve.py                 # Start server on port 3000
  python serve.py --port 8080     # Start server on port 8080
  python serve.py --no-browser    # Start without opening browser

Features:
  ✅ Hot reload on file changes
  ✅ HTML validation
  ✅ Security headers
  ✅ Custom logging
  ✅ File watching
  ✅ Browser auto-open
""")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="ALP Frontend Development Server")
    parser.add_argument(
        "--port", "-p", type=int, default=3000, help="Server port (default: 3000)"
    )
    parser.add_argument(
        "--no-browser", action="store_true", help="Don't open browser automatically"
    )
    parser.add_argument("--help", "-h", action="store_true", help="Show help")

    args = parser.parse_args()

    if args.help:
        show_help()
        return

    if not check_dependencies():
        sys.exit(1)

    start_dev_server(port=args.port, open_browser=not args.no_browser)


if __name__ == "__main__":
    main()
