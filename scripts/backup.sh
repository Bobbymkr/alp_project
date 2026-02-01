#!/bin/bash
# ALP Backup Script
# Version: 1.0
# Description: Create encrypted backups of ALP system data

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
ALP_DIR="${ALP_DIR:-.}"
BACKUP_DIR="${ALP_DIR}/data/backups"
DATA_DIR="${ALP_DIR}/data"
CONFIG_FILE="${ALP_DIR}/config.yaml"
LOG_FILE="${ALP_DIR}/logs/alp.log"
TIMESTAMP=$(date '+%Y%m%d_%H%M%S')
BACKUP_NAME="alp_backup_${TIMESTAMP}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"
ENCRYPTION_ENABLED="${BACKUP_ENCRYPTION:-true}"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_ok() {
    echo -e "${GREEN}[OK]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check required directories
    if [[ ! -d "$DATA_DIR" ]]; then
        log_error "Data directory not found: $DATA_DIR"
        exit 1
    fi
    
    # Create backup directory
    mkdir -p "$BACKUP_DIR"
    
    # Check disk space (need at least 2x the data size)
    local data_size backup_available
    data_size=$(du -sm "$DATA_DIR" | cut -f1)
    backup_available=$(df -m "$BACKUP_DIR" | awk 'NR==2 {print $4}')
    
    if [[ $((data_size * 2)) -gt $backup_available ]]; then
        log_warn "Low disk space for backup: ${backup_available}MB available, ${data_size}MB needed"
    fi
    
    log_ok "Prerequisites check passed"
}

create_backup() {
    log_info "Creating backup: $BACKUP_NAME"
    
    local backup_path="${BACKUP_DIR}/${BACKUP_NAME}"
    mkdir -p "$backup_path"
    
    # Backup ChromaDB
    log_info "Backing up ChromaDB..."
    if [[ -d "$DATA_DIR/chroma_db" ]]; then
        cp -r "$DATA_DIR/chroma_db" "$backup_path/"
        log_ok "ChromaDB backed up"
    else
        log_warn "ChromaDB directory not found"
    fi
    
    # Backup configuration
    log_info "Backing up configuration..."
    if [[ -f "$CONFIG_FILE" ]]; then
        cp "$CONFIG_FILE" "$backup_path/"
        log_ok "Configuration backed up"
    fi
    
    # Backup logs (last 7 days)
    log_info "Backing up recent logs..."
    if [[ -d "$ALP_DIR/logs" ]]; then
        mkdir -p "$backup_path/logs"
        find "$ALP_DIR/logs" -name "*.log" -mtime -7 -exec cp {} "$backup_path/logs/" \;
        log_ok "Recent logs backed up"
    fi
    
    # Backup ingestion history
    log_info "Backing up ingestion history..."
    if [[ -f "$DATA_DIR/ingestion_history.json" ]]; then
        cp "$DATA_DIR/ingestion_history.json" "$backup_path/"
        log_ok "Ingestion history backed up"
    fi
    
    # Create backup manifest
    cat > "$backup_path/manifest.json" << EOF
{
    "backup_name": "$BACKUP_NAME",
    "timestamp": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "version": "$(git -C "$ALP_DIR" describe --tags 2>/dev/null || echo 'unknown')",
    "hostname": "$(hostname)",
    "contents": [
        "chroma_db",
        "config.yaml",
        "logs",
        "ingestion_history"
    ]
}
EOF
    
    # Create archive
    log_info "Creating archive..."
    local archive_path="${BACKUP_DIR}/${BACKUP_NAME}.tar.gz"
    tar -czf "$archive_path" -C "$BACKUP_DIR" "${BACKUP_NAME}"
    
    # Encrypt if enabled
    if [[ "$ENCRYPTION_ENABLED" == "true" ]]; then
        log_info "Encrypting backup..."
        
        # Get encryption key from config
        local encryption_key
        encryption_key=$(grep -A5 "security:" "$CONFIG_FILE" 2>/dev/null | grep "secret_key" | cut -d: -f2 | xargs || true)
        
        if [[ -z "$encryption_key" ]]; then
            encryption_key="${ALP_SECRET_KEY:-default-backup-key-change-this}"
        fi
        
        # Encrypt with openssl
        openssl enc -aes-256-cbc -salt -in "$archive_path" -out "${archive_path}.enc" -k "$encryption_key"
        rm "$archive_path"
        archive_path="${archive_path}.enc"
        
        log_ok "Backup encrypted"
    fi
    
    # Clean up temp directory
    rm -rf "$backup_path"
    
    # Get file size
    local file_size
    file_size=$(du -h "$archive_path" | cut -f1)
    
    log_ok "Backup created: $archive_path ($file_size)"
    echo "$archive_path"
}

upload_to_cloud() {
    local backup_file="$1"
    
    # Check for AWS S3 configuration
    if [[ -n "${AWS_S3_BUCKET:-}" ]] && command -v aws &> /dev/null; then
        log_info "Uploading to S3..."
        aws s3 cp "$backup_file" "s3://${AWS_S3_BUCKET}/backups/"
        log_ok "Uploaded to S3"
    fi
    
    # Check for other cloud providers here
    # Add support for GCP, Azure, etc.
}

cleanup_old_backups() {
    log_info "Cleaning up old backups (retention: $RETENTION_DAYS days)..."
    
    local deleted=0
    while IFS= read -r file; do
        log_info "Removing old backup: $(basename "$file")"
        rm -f "$file"
        ((deleted++))
    done < <(find "$BACKUP_DIR" -name "alp_backup_*.tar.gz*" -mtime +$RETENTION_DAYS)
    
    if [[ $deleted -gt 0 ]]; then
        log_ok "Removed $deleted old backup(s)"
    else
        log_info "No old backups to clean up"
    fi
}

verify_backup() {
    local backup_file="$1"
    
    log_info "Verifying backup integrity..."
    
    # Check file exists and is not empty
    if [[ ! -f "$backup_file" ]] || [[ ! -s "$backup_file" ]]; then
        log_error "Backup file is empty or missing"
        return 1
    fi
    
    # Test archive integrity
    if [[ "$backup_file" == *.enc ]]; then
        # For encrypted files, we can't easily test without decrypting
        log_info "Encrypted backup - skipping integrity test"
    else
        if tar -tzf "$backup_file" > /dev/null 2>&1; then
            log_ok "Backup integrity verified"
        else
            log_error "Backup integrity check failed"
            return 1
        fi
    fi
    
    return 0
}

usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Options:
  -h, --help              Show this help message
  -d, --directory DIR     ALP directory (default: .)
  -r, --retention DAYS    Backup retention in days (default: 30)
  -n, --no-encrypt        Disable encryption
  --upload                Upload to cloud storage
  -q, --quiet             Quiet mode

Environment Variables:
  ALP_DIR                 ALP installation directory
  ALP_SECRET_KEY          Encryption key
  BACKUP_RETENTION_DAYS   Retention period
  AWS_S3_BUCKET           S3 bucket for cloud backup
  AWS_ACCESS_KEY_ID       AWS credentials
  AWS_SECRET_ACCESS_KEY   AWS credentials

Examples:
  $0                      # Create backup with defaults
  $0 -d /opt/alp          # Backup specific installation
  $0 --upload             # Backup and upload to S3
  $0 -r 7                 # Keep only 7 days of backups
EOF
}

main() {
    local upload_cloud=false
    local quiet=false
    
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                usage
                exit 0
                ;;
            -d|--directory)
                ALP_DIR="$2"
                shift 2
                ;;
            -r|--retention)
                RETENTION_DAYS="$2"
                shift 2
                ;;
            -n|--no-encrypt)
                ENCRYPTION_ENABLED="false"
                shift
                ;;
            --upload)
                upload_cloud=true
                shift
                ;;
            -q|--quiet)
                quiet=true
                exec > /dev/null
                shift
                ;;
            *)
                echo "Unknown option: $1"
                usage
                exit 1
                ;;
        esac
    done
    
    echo "========================================"
    echo "  ALP Backup Script"
    echo "========================================"
    echo ""
    
    check_prerequisites
    
    local backup_file
    backup_file=$(create_backup)
    
    verify_backup "$backup_file"
    
    if [[ "$upload_cloud" == "true" ]]; then
        upload_to_cloud "$backup_file"
    fi
    
    cleanup_old_backups
    
    echo ""
    log_ok "Backup completed successfully!"
    echo ""
    echo "Backup file: $backup_file"
    echo "Timestamp: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
    
    if [[ "$ENCRYPTION_ENABLED" == "true" ]]; then
        echo "Note: Backup is encrypted. Keep your encryption key safe!"
    fi
}

main "$@"
