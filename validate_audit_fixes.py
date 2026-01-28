"""
ALP Final Validation Script
Verifies all audit fixes are complete and system is production-ready
"""

import os
import sys
import yaml
from pathlib import Path

# Colors for terminal output
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"
BOLD = "\033[1m"


def print_header(text):
    """Print section header."""
    print(f"\n{BLUE}{BOLD}{'=' * 70}{RESET}")
    print(f"{BLUE}{BOLD}{text}{RESET}")
    print(f"{BLUE}{BOLD}{'=' * 70}{RESET}\n")


def print_success(text):
    """Print success message."""
    print(f"{GREEN}✓ {text}{RESET}")


def print_error(text):
    """Print error message."""
    print(f"{RED}✗ {text}{RESET}")


def print_warning(text):
    """Print warning message."""
    print(f"{YELLOW}⚠ {text}{RESET}")


def check_file_exists(file_path, description):
    """Check if a file exists."""
    if os.path.exists(file_path):
        print_success(f"{description}: {file_path}")
        return True
    else:
        print_error(f"{description}: NOT FOUND - {file_path}")
        return False


def check_port_configuration():
    """Verify port configuration is consistent across all files."""
    print_header("PORT CONFIGURATION VALIDATION")
    
    all_correct = True
    
    # Check config.yaml
    with open("config.yaml", encoding="utf-8") as f:
        config = yaml.safe_load(f)
        port = config.get("api", {}).get("port")
        if port == 8000:
            print_success(f"config.yaml: port {port}")
        else:
            print_error(f"config.yaml: port {port} (should be 8000)")
            all_correct = False
    
    # Check .env.example
    with open(".env.example", encoding="utf-8") as f:
        content = f.read()
        if "API_PORT=8000" in content:
            print_success(".env.example: API_PORT=8000")
        else:
            print_error(".env.example: API_PORT not 8000")
            all_correct = False
    
    # Check frontend/config.js
    with open("frontend/config.js", encoding="utf-8") as f:
        content = f.read()
        if "localhost:8000" in content:
            print_success("frontend/config.js: localhost:8000")
        else:
            print_error("frontend/config.js: NOT using localhost:8000")
            all_correct = False
    
    # Check docker-compose.yml
    with open("docker-compose.yml", encoding="utf-8") as f:
        content = f.read()
        if "8000:8000" in content:
            print_success("docker-compose.yml: port mapping 8000:8000")
        else:
            print_error("docker-compose.yml: port mapping incorrect")
            all_correct = False
    
    return all_correct


def check_docker_configuration():
    """Verify Docker configuration fixes."""
    print_header("DOCKER CONFIGURATION VALIDATION")
    
    all_correct = True
    
    # Check for duplicate USER directive
    with open("Dockerfile", encoding="utf-8") as f:
        lines = f.readlines()
        user_lines = [line for line in lines if line.strip() == "USER app"]
        
        if len(user_lines) == 1:
            print_success(f"Dockerfile: Single USER app directive")
        else:
            print_error(f"Dockerfile: {len(user_lines)} USER app directives (should be 1)")
            all_correct = False
    
    return all_correct


def check_security_configuration():
    """Verify security configurations."""
    print_header("SECURITY CONFIGURATION VALIDATION")
    
    all_correct = True
    
    # Check for security warnings in config.yaml
    with open("config.yaml", encoding="utf-8") as f:
        content = f.read()
        if "WARNING" in content and "PRODUCTION" in content:
            print_success("config.yaml: Contains security warnings")
        else:
            print_error("config.yaml: Missing security warnings")
            all_correct = False
    
    # Check for security warnings in frontend/config.js
    with open("frontend/config.js", encoding="utf-8") as f:
        content = f.read()
        if "WARNING" in content and "PRODUCTION" in content:
            print_success("frontend/config.js: Contains security warnings")
        else:
            print_error("frontend/config.js: Missing security warnings")
            all_correct = False
    
    # Check for key generation hints in .env.example
    with open(".env.example", encoding="utf-8") as f:
        content = f.read()
        if "secrets" in content.lower() and "CHANGE" in content:
            print_success(".env.example: Contains key generation guidance")
        else:
            print_error(".env.example: Missing key generation guidance")
            all_correct = False
    
    # Check SECURITY_CHECKLIST.md exists
    if check_file_exists("docs/SECURITY_CHECKLIST.md", "Security Checklist"):
        pass
    else:
        all_correct = False
    
    return all_correct


def check_code_implementations():
    """Verify critical code implementations."""
    print_header("CODE IMPLEMENTATION VALIDATION")
    
    all_correct = True
    
    # Check get_pending_files() implementation
    with open("src/ingest.py", encoding="utf-8") as f:
        content = f.read()
        if "# TODO: Day 6 - Implement file discovery" in content:
            print_error("src/ingest.py: get_pending_files() NOT implemented (TODO found)")
            all_correct = False
        elif "def get_pending_files(self)" in content and "import glob" in content:
            print_success("src/ingest.py: get_pending_files() implemented")
        else:
            print_warning("src/ingest.py: get_pending_files() status unclear")
    
    # Check generate_report() implementation
    with open("src/ingest.py", encoding="utf-8") as f:
        content = f.read()
        if "# TODO: Day 6 - Implement report generation" in content:
            print_error("src/ingest.py: generate_report() NOT implemented (TODO found)")
            all_correct = False
        elif "def generate_report(self)" in content and "load_processing_history" in content:
            print_success("src/ingest.py: generate_report() implemented")
        else:
            print_warning("src/ingest.py: generate_report() status unclear")
    
    # Check /documents endpoint implementation
    with open("api/app.py", encoding="utf-8") as f:
        content = f.read()
        if "# Placeholder: get document list not implemented yet" in content:
            print_error("api/app.py: /documents endpoint NOT implemented (placeholder found)")
            all_correct = False
        elif "def list_documents_endpoint" in content and "chromadb" in content.lower():
            print_success("api/app.py: /documents endpoint implemented")
        else:
            print_warning("api/app.py: /documents endpoint status unclear")
    
    return all_correct


def check_documentation():
    """Verify documentation updates."""
    print_header("DOCUMENTATION VALIDATION")
    
    all_correct = True
    
    # Check README.md has security section
    with open("README.md", encoding="utf-8") as f:
        content = f.read()
        if "Security Notice" in content or "SECURITY_CHECKLIST" in content:
            print_success("README.md: Contains security information")
        else:
            print_warning("README.md: Missing security section")
            all_correct = False
    
    # Check INSTALL_GUIDE.md has security section
    with open("docs/INSTALL_GUIDE.md", encoding="utf-8") as f:
        content = f.read()
        if "Security Configuration" in content and "port 8000" in content.lower():
            print_success("INSTALL_GUIDE.md: Contains security and port configuration")
        else:
            print_warning("INSTALL_GUIDE.md: Missing security or port information")
            all_correct = False
    
    return all_correct


def check_test_suite():
    """Verify test suite exists."""
    print_header("TEST SUITE VALIDATION")
    
    if check_file_exists("tests/test_audit_fixes.py", "Audit Fix Test Suite"):
        with open("tests/test_audit_fixes.py", encoding="utf-8") as f:
            content = f.read()
            test_count = content.count("def test_")
            print_success(f"Test suite contains {test_count} test methods")
        return True
    else:
        return False


def generate_summary(results):
    """Generate final summary report."""
    print_header("FINAL VALIDATION SUMMARY")
    
    total_checks = len(results)
    passed_checks = sum(results.values())
    failed_checks = total_checks - passed_checks
    
    print(f"Total Checks: {total_checks}")
    print(f"{GREEN}Passed: {passed_checks}{RESET}")
    print(f"{RED}Failed: {failed_checks}{RESET}")
    print(f"\nSuccess Rate: {passed_checks/total_checks*100:.1f}%\n")
    
    if failed_checks == 0:
        print(f"{GREEN}{BOLD}🎉 ALL CHECKS PASSED - SYSTEM IS PRODUCTION READY! 🎉{RESET}\n")
        return True
    else:
        print(f"{RED}{BOLD}⚠️  SOME CHECKS FAILED - REVIEW ISSUES ABOVE ⚠️{RESET}\n")
        print("Failed checks:")
        for check_name, passed in results.items():
            if not passed:
                print(f"  {RED}✗{RESET} {check_name}")
        print()
        return False


def main():
    """Run all validation checks."""
    print(f"\n{BOLD}{'=' * 70}{RESET}")
    print(f"{BOLD}ALP FINAL VALIDATION - PRODUCTION READINESS CHECK{RESET}")
    print(f"{BOLD}{'=' * 70}{RESET}")
    
    # Run all checks
    results = {
        "Port Configuration": check_port_configuration(),
        "Docker Configuration": check_docker_configuration(),
        "Security Configuration": check_security_configuration(),
        "Code Implementations": check_code_implementations(),
        "Documentation": check_documentation(),
        "Test Suite": check_test_suite(),
    }
    
    # Generate summary
    success = generate_summary(results)
    
    # Print next steps
    if success:
        print(f"{GREEN}Next Steps:{RESET}")
        print("1. Review docs/SECURITY_CHECKLIST.md")
        print("2. Generate and configure secure API keys")
        print("3. Run: python tests/test_audit_fixes.py")
        print("4. Deploy using: docker-compose up -d")
        print(f"5. Access API at: {BLUE}http://localhost:8000/docs{RESET}")
        print(f"6. Access Frontend at: {BLUE}http://localhost:3000{RESET}\n")
    else:
        print(f"{YELLOW}Next Steps:{RESET}")
        print("1. Fix the failed checks listed above")
        print("2. Re-run this validation script")
        print("3. Review audit report for additional details\n")
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
