#!/usr/bin/env python3
"""
ALP API Key Generator
Version: 1.0 (Production Hardening)
Description: Generate secure API keys for ALP production deployment

Usage:
    python scripts/generate_api_key.py [options]

    Options:
        --description TEXT    Description for the API key
        --save-config         Save key to config.yaml (requires backup)
        --output-file FILE    Save key to file instead of stdout
        --json                Output in JSON format

Examples:
    # Generate and display key
    python scripts/generate_api_key.py

    # Generate with description
    python scripts/generate_api_key.py --description "Production API Key for Web Frontend"

    # Save to config.yaml (with automatic backup)
    python scripts/generate_api_key.py --save-config --description "Production Key"

    # Output to file
    python scripts/generate_api_key.py --output-file api_key.txt

    # Output as JSON
    python scripts/generate_api_key.py --json

Security Notes:
    - API keys are generated using cryptographically secure random bytes
    - Keys are never logged or stored in plain text unless explicitly saved
    - Always backup your config.yaml before using --save-config
    - Store keys securely (e.g., in environment variables or secrets manager)
"""

import argparse
import json
import os
import secrets
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

import yaml


def generate_api_key(description: str = "") -> Dict[str, str]:
    """
    Generate a secure API key with metadata.

    Args:
        description: Optional description for the key

    Returns:
        Dictionary containing key data and metadata
    """
    # Generate key components
    key_id = str(uuid.uuid4())[:8]
    secret_part = secrets.token_urlsafe(32)

    # Format: sk-alp-<id>-<secret>
    # This format is easy to identify but secure
    api_key = f"sk-alp-{key_id}-{secret_part}"

    # Generate metadata
    key_data = {
        "key": api_key,
        "id": key_id,
        "description": description,
        "created": datetime.now().isoformat(),
        "created_by": os.environ.get("USER", "unknown"),
        "active": True,
        "last_used": None,
        "usage_count": 0,
    }

    return key_data


def backup_config(config_path: Path) -> Optional[Path]:
    """
    Create a backup of the config file before modification.

    Args:
        config_path: Path to config.yaml

    Returns:
        Path to backup file or None if backup failed
    """
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = config_path.parent / f"config_backup_{timestamp}.yaml"
        shutil.copy2(config_path, backup_path)
        return backup_path
    except Exception as e:
        print(f"⚠️  Warning: Could not create backup: {e}", file=sys.stderr)
        return None


def save_to_config(key_data: Dict[str, str], config_path: Path) -> bool:
    """
    Save API key to config.yaml.

    Args:
        key_data: API key data dictionary
        config_path: Path to config.yaml

    Returns:
        True if saved successfully, False otherwise
    """
    try:
        # Backup first
        backup_path = backup_config(config_path)
        if backup_path:
            print(f"✅ Config backed up to: {backup_path}")

        # Load existing config
        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        if config is None:
            config = {}

        # Initialize api section if needed
        if "api" not in config:
            config["api"] = {}

        # Store only the key (not metadata) in config
        config["api"]["api_key"] = key_data["key"]

        # Save back to file
        with open(config_path, "w") as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        return True

    except Exception as e:
        print(f"❌ Error saving to config: {e}", file=sys.stderr)
        return False


def print_banner():
    """Print script banner."""
    print("=" * 70)
    print("ALP API Key Generator")
    print("=" * 70)
    print()


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate secure API keys for ALP",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s
  %(prog)s --description "Production Key" --json
  %(prog)s --save-config --description "Web Frontend"
  %(prog)s --output-file api_key.txt
        """,
    )

    parser.add_argument(
        "--description",
        type=str,
        default="",
        help="Description for the API key (e.g., 'Production Web Key')",
    )

    parser.add_argument(
        "--save-config",
        action="store_true",
        help="Save key to config.yaml (creates automatic backup)",
    )

    parser.add_argument(
        "--output-file", type=str, help="Save key to specified file instead of stdout"
    )

    parser.add_argument("--json", action="store_true", help="Output in JSON format")

    parser.add_argument(
        "--config-path",
        type=str,
        default="config.yaml",
        help="Path to config.yaml (default: config.yaml)",
    )

    args = parser.parse_args()

    # Print banner (unless JSON output)
    if not args.json:
        print_banner()

    # Generate key
    key_data = generate_api_key(args.description)

    # Save to config if requested
    if args.save_config:
        config_path = Path(args.config_path)
        if not config_path.exists():
            print(f"❌ Config file not found: {config_path}", file=sys.stderr)
            sys.exit(1)

        if not args.json:
            print(f"💾 Saving API key to {config_path}...")

        if save_to_config(key_data, config_path):
            if not args.json:
                print("✅ API key saved to config.yaml")
                print("📝 Remember to restart ALP for changes to take effect")
        else:
            print("❌ Failed to save API key to config", file=sys.stderr)
            sys.exit(1)

    # Output key
    if args.output_file:
        try:
            with open(args.output_file, "w") as f:
                if args.json:
                    json.dump(key_data, f, indent=2)
                else:
                    f.write(f"ALP_API_KEY={key_data['key']}\n")
                    if key_data["description"]:
                        f.write(f"# Description: {key_data['description']}\n")
                    f.write(f"# Created: {key_data['created']}\n")

            if not args.json:
                print(f"✅ API key saved to: {args.output_file}")
        except Exception as e:
            print(f"❌ Error writing to file: {e}", file=sys.stderr)
            sys.exit(1)

    # Print to stdout
    if not args.output_file:
        if args.json:
            print(json.dumps(key_data, indent=2))
        else:
            print("🔑 Generated API Key:")
            print()
            print("=" * 70)
            print(key_data["key"])
            print("=" * 70)
            print()
            print("📋 Key Metadata:")
            print(f"   ID:          {key_data['id']}")
            print(f"   Description: {key_data['description'] or 'N/A'}")
            print(f"   Created:     {key_data['created']}")
            print(f"   Status:      {'Active' if key_data['active'] else 'Inactive'}")
            print()
            print("🔐 Security Recommendations:")
            print("   1. Store this key securely (e.g., in environment variables)")
            print("   2. Do not commit this key to version control")
            print("   3. Rotate keys periodically for security")
            print("   4. Use different keys for different environments")
            print()
            print("📖 Usage:")
            print("   Include in HTTP header: X-API-Key: <your-key>")
            print("   Or set environment variable: export ALP_API_KEY=<your-key>")

            if not args.save_config:
                print()
                print("💡 To save this key to config.yaml:")
                print(
                    f'   python scripts/generate_api_key.py --save-config --description "{args.description}"'
                )

    return 0


if __name__ == "__main__":
    sys.exit(main())
