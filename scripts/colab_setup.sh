#!/bin/bash
# Colab Setup Script for ALP (Autonomous Learning Project)
# This script installs all necessary dependencies to run ALP in a Google Colab environment.

echo "Setting up ALP for Google Colab..."

# 1. Update package list
sudo apt-get update
sudo apt-get install -y zstd

# 2. Install Neo4j Community Edition (for Knowledge Graph)
echo "Installing Neo4j..."
wget -O - https://debian.neo4j.com/neotechnology.gpg.key | sudo apt-key add -
echo 'deb https://debian.neo4j.com stable latest' | sudo tee /etc/apt/sources.list.d/neo4j.list
sudo apt-get update
sudo apt-get install neo4j -y

# 3. Configure and start Neo4j
echo "Configuring Neo4j..."
sudo service neo4j stop
# Set initial password (neo4j/ColabTest123) BEFORE starting
sudo neo4j-admin dbms set-initial-password ColabTest123
echo "Starting Neo4j service..."
sudo service neo4j start
# Wait for Neo4j to spin up
sleep 10

# 4. Install Ollama (for LLM generation and embeddings)
echo "Installing Ollama..."
curl -fsSL https://ollama.com/install.sh | sh

# 5. Start Ollama in the background
echo "Starting Ollama service..."
ollama serve &
# Wait for Ollama to spin up
sleep 10

# 6. Pull essential models
echo "Pulling Ollama models..."
ollama pull llama3:8b
ollama pull nomic-embed-text

# 7. Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# 8. Set environment variables
export PYTHONPATH="/content/alp_project"
export ALP_ENV="colab"

echo "Setup complete! You can now run the ALPAgent with:"
echo "python -m pytest tests/integration/ -v"
