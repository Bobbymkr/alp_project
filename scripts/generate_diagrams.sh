#!/bin/bash

# Generate SVG diagrams from .dot files
echo "Generating diagrams..."

# Check if Graphviz is installed
if ! command -v dot &> /dev/null; then
    echo "Graphviz is not installed. Please install it first:"
    echo "  • Ubuntu/Debian: sudo apt-get install graphviz"
    echo "  • macOS: brew install graphviz"
    echo "  • Windows: Download from https://graphviz.org/download/"
    exit 1
fi

# Generate SVG from usage flow diagram
mkdir -p docs/diagrams
dot -Tsvg docs/diagrams/usage_flow.dot -o docs/diagrams/usage_flow.svg

if [ $? -eq 0 ]; then
    echo "✅ Diagram generated successfully: docs/diagrams/usage_flow.svg"
else
    echo "❌ Failed to generate diagram"
    exit 1
fi