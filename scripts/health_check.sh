#!/bin/bash
# ALP Health Check Script
# Version: 1.0
# Description: Monitor ALP system health and API status

set -euo pipefail

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
API_HOST="${API_HOST:-localhost}"
API_PORT="${API_PORT:-8000}"
API_BASE_URL="http://${API_HOST}:${API_PORT}"
TIMEOUT=10

# Exit codes
EXIT_OK=0
EXIT_WARNING=1
EXIT_CRITICAL=2
EXIT_UNKNOWN=3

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

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "Required command not found: $1"
        exit $EXIT_UNKNOWN
    fi
}

check_api_health() {
    log_info "Checking API health..."
    
    if curl -sf --max-time "$TIMEOUT" "${API_BASE_URL}/health" > /dev/null 2>&1; then
        log_ok "API health check passed"
        return 0
    else
        log_error "API health check failed"
        return 1
    fi
}

check_api_status() {
    log_info "Checking API status..."
    
    local response
    if ! response=$(curl -sf --max-time "$TIMEOUT" "${API_BASE_URL}/status" 2>/dev/null); then
        log_warn "API status check failed (may require authentication)"
        return 1
    fi
    
    # Parse response
    local status model device doc_count
    status=$(echo "$response" | jq -r '.status // "unknown"')
    model=$(echo "$response" | jq -r '.model // "unknown"')
    device=$(echo "$response" | jq -r '.device // "unknown"')
    doc_count=$(echo "$response" | jq -r '.document_count // 0')
    
    log_ok "API Status: $status"
    log_info "Model: $model"
    log_info "Device: $device"
    log_info "Documents: $doc_count"
    
    return 0
}

check_disk_space() {
    log_info "Checking disk space..."
    
    local usage
    usage=$(df -h . | awk 'NR==2 {print $5}' | sed 's/%//')
    
    if [[ "$usage" -gt 90 ]]; then
        log_error "Disk usage critical: ${usage}%"
        return 1
    elif [[ "$usage" -gt 80 ]]; then
        log_warn "Disk usage high: ${usage}%"
        return 1
    else
        log_ok "Disk usage: ${usage}%"
        return 0
    fi
}

check_memory() {
    log_info "Checking memory..."
    
    if command -v free &> /dev/null; then
        local mem_usage
        mem_usage=$(free | awk 'NR==2{printf "%.0f", $3*100/$2}')
        
        if [[ "$mem_usage" -gt 90 ]]; then
            log_error "Memory usage critical: ${mem_usage}%"
            return 1
        elif [[ "$mem_usage" -gt 80 ]]; then
            log_warn "Memory usage high: ${mem_usage}%"
            return 1
        else
            log_ok "Memory usage: ${mem_usage}%"
            return 0
        fi
    else
        log_warn "Cannot check memory (free command not available)"
        return 0
    fi
}

check_docker_containers() {
    log_info "Checking Docker containers..."
    
    if ! command -v docker &> /dev/null; then
        log_info "Docker not installed, skipping container check"
        return 0
    fi
    
    local running_containers
    running_containers=$(docker ps --filter "name=alp" --format "{{.Names}}" 2>/dev/null || true)
    
    if [[ -z "$running_containers" ]]; then
        log_warn "No ALP containers running"
        return 1
    else
        log_ok "Running containers:"
        echo "$running_containers" | while read -r container; do
            echo "  - $container"
        done
        return 0
    fi
}

check_logs() {
    log_info "Checking recent errors in logs..."
    
    local log_dir="${ALP_LOG_DIR:-./logs}"
    
    if [[ ! -d "$log_dir" ]]; then
        log_warn "Log directory not found: $log_dir"
        return 0
    fi
    
    # Check for recent errors (last 5 minutes)
    local error_count
    error_count=$(find "$log_dir" -name "*.log" -mmin -5 -exec grep -c "ERROR\|CRITICAL" {} + 2>/dev/null | awk '{sum+=$1} END {print sum}')
    
    if [[ "${error_count:-0}" -gt 0 ]]; then
        log_warn "Found $error_count errors in recent logs"
        return 1
    else
        log_ok "No recent errors in logs"
        return 0
    fi
}

check_backup() {
    log_info "Checking backup status..."
    
    local backup_dir="${ALP_BACKUP_DIR:-./data/backups}"
    
    if [[ ! -d "$backup_dir" ]]; then
        log_warn "Backup directory not found: $backup_dir"
        return 0
    fi
    
    # Check for recent backup (last 7 days)
    local recent_backup
    recent_backup=$(find "$backup_dir" -name "*.enc" -mtime -7 2>/dev/null | head -1)
    
    if [[ -n "$recent_backup" ]]; then
        log_ok "Recent backup found: $(basename "$recent_backup")"
        return 0
    else
        log_warn "No recent backup found (last 7 days)"
        return 1
    fi
}

print_summary() {
    echo ""
    echo "========================================"
    echo "  Health Check Summary"
    echo "========================================"
    echo ""
    echo "API URL: ${API_BASE_URL}"
    echo "Timestamp: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
    
    if [[ $exit_code -eq $EXIT_OK ]]; then
        echo -e "${GREEN}✓ All checks passed${NC}"
    elif [[ $exit_code -eq $EXIT_WARNING ]]; then
        echo -e "${YELLOW}⚠ Warnings detected${NC}"
    else
        echo -e "${RED}✗ Critical issues found${NC}"
    fi
    echo ""
}

usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Options:
  -h, --help          Show this help message
  -H, --host HOST     API host (default: localhost)
  -p, --port PORT     API port (default: 8000)
  -t, --timeout SEC   Timeout in seconds (default: 10)
  -q, --quiet         Quiet mode (exit codes only)

Exit codes:
  0 - All checks passed
  1 - Warnings detected
  2 - Critical issues found
  3 - Unknown error

Examples:
  $0                          # Basic health check
  $0 -H api.example.com -p 443  # Check remote server
  $0 -q                       # Quiet mode (for scripts)
EOF
}

main() {
    # Parse arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            -h|--help)
                usage
                exit $EXIT_OK
                ;;
            -H|--host)
                API_HOST="$2"
                shift 2
                ;;
            -p|--port)
                API_PORT="$2"
                shift 2
                ;;
            -t|--timeout)
                TIMEOUT="$2"
                shift 2
                ;;
            -q|--quiet)
                exec > /dev/null
                shift
                ;;
            *)
                echo "Unknown option: $1"
                usage
                exit $EXIT_UNKNOWN
                ;;
        esac
    done
    
    # Update URL
    API_BASE_URL="http://${API_HOST}:${API_PORT}"
    
    log_info "Starting ALP health check..."
    log_info "API URL: ${API_BASE_URL}"
    echo ""
    
    # Track results
    local warnings=0
    local critical=0
    
    # Run checks
    check_command curl || exit $EXIT_UNKNOWN
    check_command jq || exit $EXIT_UNKNOWN
    
    if ! check_api_health; then
        ((critical++))
    fi
    
    if ! check_api_status; then
        ((warnings++))
    fi
    
    if ! check_disk_space; then
        ((warnings++))
    fi
    
    if ! check_memory; then
        ((warnings++))
    fi
    
    if ! check_docker_containers; then
        ((warnings++))
    fi
    
    if ! check_logs; then
        ((warnings++))
    fi
    
    if ! check_backup; then
        ((warnings++))
    fi
    
    # Determine exit code
    if [[ $critical -gt 0 ]]; then
        exit_code=$EXIT_CRITICAL
    elif [[ $warnings -gt 0 ]]; then
        exit_code=$EXIT_WARNING
    else
        exit_code=$EXIT_OK
    fi
    
    print_summary
    
    exit $exit_code
}

main "$@"
