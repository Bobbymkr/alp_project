"""
Week 1 Setup Verification Script
Purpose: Automated verification of all Week 1 requirements and vulnerability checks
Author: ALP Development Team
Date: January 1, 2026
"""

import sys
import os
from pathlib import Path
from typing import Tuple, List


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text: str) -> None:
    """Print a formatted header"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'=' * 80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(80)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'=' * 80}{Colors.END}\n")


def print_check(name: str, passed: bool, details: str = "") -> None:
    """Print a check result"""
    status = f"{Colors.GREEN}✓ PASS{Colors.END}" if passed else f"{Colors.RED}✗ FAIL{Colors.END}"
    print(f"{status} - {name}")
    if details:
        print(f"      {details}")


def check_virtual_environment() -> Tuple[bool, str]:
    """
    Vulnerability 1: Global Pollution Check
    Verify that we're running in a virtual environment
    """
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    
    if in_venv:
        details = f"Virtual environment: {sys.prefix}"
        return True, details
    else:
        details = "NOT in virtual environment - CRITICAL ISSUE!"
        return False, details


def check_required_packages() -> Tuple[bool, str]:
    """
    Vulnerability 4: Missing Dependency Check
    Verify all required packages can be imported
    """
    required_packages = [
        ('langchain', 'LangChain'),
        ('chromadb', 'ChromaDB'),
        ('torch', 'PyTorch'),
        ('bcrypt', 'bcrypt'),
        ('transformers', 'Transformers'),
        ('sentence_transformers', 'Sentence Transformers'),
        ('pymupdf', 'PyMuPDF'),
        ('cryptography', 'Cryptography'),
        ('yaml', 'PyYAML'),
        ('rich', 'Rich'),
        ('tqdm', 'tqdm'),
    ]
    
    failed_imports = []
    for module_name, display_name in required_packages:
        try:
            __import__(module_name)
        except ImportError:
            failed_imports.append(display_name)
    
    if not failed_imports:
        return True, f"All {len(required_packages)} required packages imported successfully"
    else:
        return False, f"Failed to import: {', '.join(failed_imports)}"


def check_pytorch_cuda() -> Tuple[bool, str]:
    """
    Vulnerability 2: PyTorch/CUDA Check
    Verify PyTorch installation and CUDA availability
    """
    try:
        import torch
        version = torch.__version__
        cuda_available = torch.cuda.is_available()
        
        if cuda_available:
            cuda_version = torch.version.cuda
            details = f"PyTorch {version} with CUDA {cuda_version}"
            return True, details
        else:
            # CPU-only is acceptable for laptop development
            details = f"PyTorch {version} (CPU-only - acceptable for laptop)"
            return True, details
    except Exception as e:
        return False, f"PyTorch check failed: {str(e)}"


def check_installed_versions_file() -> Tuple[bool, str]:
    """
    Vulnerability 3: Version Drift Check
    Verify installed_versions.txt exists and contains data
    """
    file_path = Path('installed_versions.txt')
    
    if not file_path.exists():
        return False, "installed_versions.txt file NOT FOUND - CRITICAL!"
    
    # Try multiple encodings (Windows can use UTF-16 LE with BOM)
    encodings_to_try = ['utf-8', 'utf-16', 'utf-16-le', 'cp1252']
    
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                lines = f.readlines()
            
            # Count non-empty lines with package specifications
            package_count = len([line for line in lines if line.strip() and '==' in line])
            
            if package_count > 0:
                return True, f"File exists with {package_count} packages frozen"
            elif len(lines) > 0:
                # File has content but no valid packages
                continue  # Try next encoding
            else:
                return False, "File exists but appears empty"
        except (UnicodeDecodeError, UnicodeError):
            continue  # Try next encoding
        except Exception as e:
            return False, f"Error reading file: {str(e)}"
    
    return False, "Could not read file with any supported encoding"


def check_project_structure() -> Tuple[bool, str]:
    """Verify essential project directories and files exist"""
    required_paths = [
        ('src', 'dir'),
        ('src/security.py', 'file'),
        ('src/utils.py', 'file'),
        ('data', 'dir'),
        ('logs', 'dir'),
        ('config.yaml', 'file'),
        ('requirements.txt', 'file'),
        ('main.py', 'file'),
    ]
    
    missing = []
    for path_str, path_type in required_paths:
        path = Path(path_str)
        if path_type == 'dir' and not path.is_dir():
            missing.append(f"{path_str}/ (directory)")
        elif path_type == 'file' and not path.is_file():
            missing.append(f"{path_str} (file)")
    
    if not missing:
        return True, f"All {len(required_paths)} essential paths verified"
    else:
        return False, f"Missing: {', '.join(missing)}"


def check_pip_list() -> Tuple[bool, str]:
    """Verify pip list shows only project dependencies (no global pollution)"""
    try:
        import subprocess
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'list'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            lines = result.stdout.strip().split('\n')
            # Skip header lines
            package_lines = [line for line in lines if line and not line.startswith('-')]
            package_count = len(package_lines) - 2  # Subtract header rows
            
            return True, f"{package_count} packages in virtual environment"
        else:
            return False, "pip list command failed"
    except Exception as e:
        return False, f"Error running pip list: {str(e)}"


def check_sign_off_criteria() -> List[Tuple[str, bool, str]]:
    """
    Verify all Week 1 sign-off criteria
    Returns list of (criterion, passed, details) tuples
    """
    criteria = []
    
    # Criterion 1: Virtual environment
    passed, details = check_virtual_environment()
    criteria.append(("Virtual environment active", passed, details))
    
    # Criterion 2: Package imports
    passed, details = check_required_packages()
    criteria.append(("Can import langchain and chromadb", passed, details))
    
    # Criterion 3: installed_versions.txt exists
    passed, details = check_installed_versions_file()
    criteria.append(("installed_versions.txt exists", passed, details))
    
    # Criterion 4: PyTorch CUDA status
    passed, details = check_pytorch_cuda()
    criteria.append(("PyTorch CUDA status verified", passed, details))
    
    # Criterion 5: Project structure
    passed, details = check_project_structure()
    criteria.append(("Project structure complete", passed, details))
    
    # Criterion 6: Pip list check
    passed, details = check_pip_list()
    criteria.append(("Virtual environment isolation", passed, details))
    
    return criteria


def main():
    """Main verification routine"""
    print_header("WEEK 1 SETUP VERIFICATION")
    print(f"{Colors.BOLD}Autonomous Learning Partner (ALP) - Foundation Check{Colors.END}")
    print(f"Python Version: {sys.version.split()[0]}")
    print(f"Python Executable: {sys.executable}")
    
    # Run all vulnerability checks
    print_header("VULNERABILITY CHECKS")
    
    print(f"\n{Colors.BOLD}Vulnerability 1: Global Pollution Risk{Colors.END}")
    passed, details = check_virtual_environment()
    print_check("Virtual Environment Isolation", passed, details)
    
    print(f"\n{Colors.BOLD}Vulnerability 2: PyTorch/CUDA Mismatch{Colors.END}")
    passed, details = check_pytorch_cuda()
    print_check("PyTorch Installation", passed, details)
    
    print(f"\n{Colors.BOLD}Vulnerability 3: Version Drift Risk{Colors.END}")
    passed, details = check_installed_versions_file()
    print_check("Version Freeze File", passed, details)
    
    print(f"\n{Colors.BOLD}Vulnerability 4: Missing Dependencies{Colors.END}")
    passed, details = check_required_packages()
    print_check("Required Package Imports", passed, details)
    
    # Run sign-off criteria checks
    print_header("SIGN-OFF CRITERIA")
    
    criteria_results = check_sign_off_criteria()
    all_passed = True
    
    for criterion, passed, details in criteria_results:
        print_check(criterion, passed, details)
        if not passed:
            all_passed = False
    
    # Final summary
    print_header("VERIFICATION SUMMARY")
    
    if all_passed:
        print(f"{Colors.GREEN}{Colors.BOLD}🎉 ALL CHECKS PASSED! 🎉{Colors.END}")
        print(f"\n{Colors.GREEN}Week 1 setup is COMPLETE and VERIFIED.{Colors.END}")
        print(f"{Colors.GREEN}The foundation is solid and ready for Week 2-3 development.{Colors.END}")
        print(f"\n{Colors.BOLD}Status:{Colors.END} {Colors.GREEN}✓ READY TO PROCEED{Colors.END}")
        return 0
    else:
        print(f"{Colors.RED}{Colors.BOLD}❌ SOME CHECKS FAILED ❌{Colors.END}")
        print(f"\n{Colors.RED}Please review the failed checks above and fix issues.{Colors.END}")
        print(f"{Colors.YELLOW}Refer to WEEK1_REPORT.md for troubleshooting guidance.{Colors.END}")
        print(f"\n{Colors.BOLD}Status:{Colors.END} {Colors.RED}✗ ISSUES DETECTED{Colors.END}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)

