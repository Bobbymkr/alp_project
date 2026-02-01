#!/bin/bash
# ALP Production Setup Script
# Version: 1.0
# Description: Automated setup for ALP production deployment on Ubuntu/Debian

set -euo pipefail  # Exit on error, undefined vars, pipe failures

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
ALP_DIR="${ALP_DIR:-/opt/alp}"
ALP_USER="${ALP_USER:-alp}"
ALP_GROUP="${ALP_GROUP:-alp}"
REQUIRED_DISK_GB=50
REQUIRED_RAM_GB=8

# Functions
print_banner() {
    echo ""
    echo "========================================"
    echo "  ALP Production Setup Script"
    echo "  Autonomous Learning Partner"
    echo "========================================"
    echo ""
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_root() {
    if [[ $EUID -ne 0 ]]; then
        log_error "This script must be run as root or with sudo"
        exit 1
    fi
}

check_system_requirements() {
    log_info "Checking system requirements..."
    
    # Check disk space
    available_gb=$(df -BG "$ALP_DIR" 2>/dev/null | awk 'NR==2 {print $4}' | sed 's/G//')
    if [[ -z "$available_gb" ]]; then
        available_gb=$(df -BG / | awk 'NR==2 {print $4}' | sed 's/G//')
    fi
    
    if [[ "$available_gb" -lt "$REQUIRED_DISK_GB" ]]; then
        log_warning "Low disk space: ${available_gb}GB available, ${REQUIRED_DISK_GB}GB recommended"
    else
        log_success "Disk space: ${available_gb}GB available ✓"
    fi
    
    # Check RAM
    total_ram_gb=$(free -g | awk 'NR==2{printf "%.0f", $2}')
    if [[ "$total_ram_gb" -lt "$REQUIRED_RAM_GB" ]]; then
        log_warning "Low RAM: ${total_ram_gb}GB, ${REQUIRED_RAM_GB}GB recommended"
    else
        log_success "RAM: ${total_ram_gb}GB ✓"
    fi
    
    # Check architecture
    arch=$(uname -m)
    if [[ "$arch" != "x86_64" ]]; then
        log_warning "Architecture: $arch (x86_64 recommended)"
    else
        log_success "Architecture: $arch ✓"
    fi
}

install_system_dependencies() {
    log_info "Installing system dependencies..."
    
    apt-get update
    
    # Install essential packages
    apt-get install -y \
        curl \
        wget \
        git \
        build-essential \
        python3.11 \
        python3.11-venv \
        python3-pip \
        software-properties-common \
        apt-transport-https \
        ca-certificates \
        gnupg \
        lsb-release \
        jq
    
    log_success "System dependencies installed ✓"
}

install_docker() {
    log_info "Installing Docker..."
    
    if command -v docker &> /dev/null; then
        log_success "Docker already installed ✓"
        return
    fi
    
    # Add Docker's official GPG key
    mkdir -p /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    
    # Set up the repository
    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
        $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null
    
    # Install Docker
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    
    # Start Docker
    systemctl start docker
    systemctl enable docker
    
    log_success "Docker installed ✓"
}

create_user() {
    log_info "Creating ALP user..."
    
    if id "$ALP_USER" &>/dev/null; then
        log_success "User $ALP_USER already exists ✓"
    else
        groupadd -f "$ALP_GROUP"
        useradd -r -g "$ALP_GROUP" -d "$ALP_DIR" -s /bin/bash "$ALP_USER"
        log_success "User $ALP_USER created ✓"
    fi
    
    # Add current user to docker group
    usermod -aG docker "$ALP_USER"
}

setup_directories() {
    log_info "Setting up directories..."
    
    # Create ALP directory
    mkdir -p "$ALP_DIR"
    
    # Create data directories
    mkdir -p "$ALP_DIR/data/"{chroma_db,new_books,backups}
    mkdir -p "$ALP_DIR/logs"
    mkdir -p "$ALP_DIR/scripts"
    
    # Set ownership
    chown -R "$ALP_USER:$ALP_GROUP" "$ALP_DIR"
    
    log_success "Directories created ✓"
}

clone_repository() {
    log_info "Cloning ALP repository..."
    
    if [[ -d "$ALP_DIR/.git" ]]; then
        log_info "Repository already exists, pulling latest..."
        cd "$ALP_DIR"
        sudo -u "$ALP_USER" git pull
    else
        sudo -u "$ALP_USER" git clone https://github.com/Bobbymkr/alp.git "$ALP_DIR"
    fi
    
    log_success "Repository cloned ✓"
}

setup_python_environment() {
    log_info "Setting up Python environment..."
    
    cd "$ALP_DIR"
    
    # Create virtual environment
    sudo -u "$ALP_USER" python3.11 -m venv venv
    
    # Activate and install dependencies
    sudo -u "$ALP_USER" bash -c "
        source venv/bin/activate &&
        pip install --upgrade pip setuptools wheel &&
        pip install -r requirements.txt
    "
    
    log_success "Python environment set up ✓"
}

generate_api_key() {
    log_info "Generating API key..."
    
    cd "$ALP_DIR"
    
    # Generate and save API key
    sudo -u "$ALP_USER" bash -c "
        source venv/bin/activate &&
        python scripts/generate_api_key.py --description 'Production API Key' --save-config
    "
    
    log_success "API key generated and saved ✓"
}

setup_configuration() {
    log_info "Setting up production configuration..."
    
    cd "$ALP_DIR"
    
    # Copy production config
    if [[ -f "config.production.yaml" ]]; then
        cp config.production.yaml config.yaml
        log_info "Production configuration applied"
    fi
    
    # Create .env file if it doesn't exist
    if [[ ! -f ".env" ]]; then
        if [[ -f ".env.example" ]]; then
            cp .env.example .env
            log_info "Created .env file from template"
            log_warning "⚠️  Please edit .env and set your ALP_API_KEY"
        fi
    fi
    
    # Set permissions
    chown "$ALP_USER:$ALP_GROUP" config.yaml
    chmod 600 config.yaml
    
    log_success "Configuration set up ✓"
}

create_systemd_service() {
    log_info "Creating systemd service..."
    
    cat > /etc/systemd/system/alp-api.service << EOF
[Unit]
Description=ALP API Server
After=network.target docker.service
Requires=docker.service

[Service]
Type=simple
User=$ALP_USER
Group=$ALP_GROUP
WorkingDirectory=$ALP_DIR
Environment=ALP_DIR=$ALP_DIR
Environment=PATH=$ALP_DIR/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

# Docker compose command
ExecStart=/usr/bin/docker-compose -f $ALP_DIR/docker-compose.prod.yml up
ExecStop=/usr/bin/docker-compose -f $ALP_DIR/docker-compose.prod.yml down
ExecReload=/usr/bin/docker-compose -f $ALP_DIR/docker-compose.prod.yml restart

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    systemctl enable alp-api.service
    
    log_success "Systemd service created ✓"
}

setup_firewall() {
    log_info "Setting up firewall..."
    
    # Check if ufw is installed
    if command -v ufw &> /dev/null; then
        ufw --force reset
        ufw default deny incoming
        ufw default allow outgoing
        ufw allow ssh
        ufw allow 8000/tcp  # API port
        ufw allow 3000/tcp  # Frontend port (optional)
        
        # Enable firewall
        ufw --force enable
        
        log_success "Firewall configured ✓"
    else
        log_warning "ufw not installed, skipping firewall setup"
    fi
}

print_summary() {
    echo ""
    echo "========================================"
    echo -e "${GREEN}  Setup Complete!${NC}"
    echo "========================================"
    echo ""
    echo "ALP has been installed to: $ALP_DIR"
    echo ""
    echo "Next steps:"
    echo "  1. Edit configuration:"
    echo "     nano $ALP_DIR/.env"
    echo ""
    echo "  2. Start ALP (Docker):"
    echo "     cd $ALP_DIR"
    echo "     docker-compose -f docker-compose.prod.yml up -d"
    echo ""
    echo "  3. Or start as systemd service:"
    echo "     systemctl start alp-api"
    echo ""
    echo "  4. Check status:"
    echo "     curl http://localhost:8000/health"
    echo ""
    echo "  5. View logs:"
    echo "     docker-compose -f docker-compose.prod.yml logs -f"
    echo ""
    echo "Documentation:"
    echo "  - Deployment Guide: $ALP_DIR/docs/DEPLOYMENT.md"
    echo "  - User Guide: $ALP_DIR/docs/USER_GUIDE.md"
    echo ""
    echo "========================================"
}

main() {
    print_banner
    
    check_root
    check_system_requirements
    
    log_info "Starting ALP production setup..."
    
    install_system_dependencies
    install_docker
    create_user
    setup_directories
    clone_repository
    setup_python_environment
    generate_api_key
    setup_configuration
    create_systemd_service
    setup_firewall
    
    print_summary
}

# Run main function
main "$@"
