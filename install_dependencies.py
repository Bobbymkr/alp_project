"""
Install Dependencies for Embedding Generation Test
Works in both CMD and PowerShell: python install_dependencies.py
"""

import subprocess
import sys
import shutil
import platform

def check_prerequisites():
    """Check if Python and pip are available."""
    issues = []
    
    # Check Python
    if not shutil.which("python"):
        issues.append("Python not found in PATH")
    else:
        # Check Python version
        try:
            result = subprocess.run(
                [sys.executable, "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            version_str = result.stdout.strip()
            # Extract version number
            version_parts = version_str.split()[-1].split(".")
            major, minor = int(version_parts[0]), int(version_parts[1])
            if major < 3 or (major == 3 and minor < 8):
                issues.append(f"Python 3.8+ required, found {version_str}")
        except Exception as e:
            issues.append(f"Could not check Python version: {e}")
    
    # Check pip
    if not shutil.which("pip"):
        issues.append("pip not found in PATH")
    
    return issues

def run_command(command_list, description, check_only=False, show_progress=False):
    """
    Run a command and return success status.
    
    Args:
        command_list: List of command parts (safer than shell=True)
        description: Description for error messages
        check_only: If True, suppress output
        show_progress: If True, show real-time output
        
    Returns:
        Tuple of (success, stdout, stderr)
    """
    try:
        if show_progress:
            # Show real-time output for installations
            result = subprocess.run(
                command_list,
                text=True,
                timeout=600  # 10 minute timeout for installations
            )
            return result.returncode == 0, "", ""
        else:
            result = subprocess.run(
                command_list,
                capture_output=True,
                text=True,
                timeout=300 if not check_only else 30  # 5 min for install, 30 sec for check
            )
            return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        print(f"  [ERROR] {description} timed out")
        return False, "", "Timeout"
    except FileNotFoundError:
        print(f"  [ERROR] Command not found: {command_list[0]}")
        return False, "", "Command not found"
    except Exception as e:
        print(f"  [ERROR] {description} failed: {e}")
        return False, "", str(e)

def check_package(package_name, import_command):
    """
    Check if a Python package is installed.
    
    Uses subprocess list format to avoid quote escaping issues.
    """
    # Use list format to avoid quote issues
    cmd = [sys.executable, "-c", import_command]
    success, stdout, stderr = run_command(
        cmd,
        f"Checking {package_name}",
        check_only=True
    )
    return success, stdout

def install_package(package_name, upgrade=False, show_progress=False):
    """
    Install a Python package.
    
    Args:
        package_name: Name of package to install
        upgrade: If True, upgrade existing package
        show_progress: If True, show installation progress
        
    Returns:
        Tuple of (success, stderr) for error reporting
    """
    cmd = ["pip", "install", package_name]
    if upgrade:
        cmd.append("--upgrade")
    if not show_progress:
        cmd.append("--quiet")
    
    success, stdout, stderr = run_command(
        cmd,
        f"Installing {package_name}",
        show_progress=show_progress
    )
    return success, stderr

def main():
    print("=" * 70)
    print("Checking and Installing Dependencies for Embedding Generation Test")
    print("=" * 70)
    
    # Check prerequisites
    print("\n[PREREQUISITES] Checking prerequisites...")
    print("-" * 70)
    prerequisites_issues = check_prerequisites()
    if prerequisites_issues:
        print("[ERROR] Prerequisites not met:")
        for issue in prerequisites_issues:
            print(f"  - {issue}")
        print("\nPlease install Python 3.8+ and pip, then try again.")
        return 1
    else:
        print("[OK] Prerequisites met")
        print(f"  Python: {sys.executable}")
        print(f"  Platform: {platform.system()} {platform.release()}")
    
    # Check what's already installed
    print("\n[CHECK] Checking existing installations...")
    print("-" * 70)
    
    # Check TensorFlow
    print("Checking TensorFlow...", end=" ")
    tf_installed, tf_version = check_package("TensorFlow", "import tensorflow as tf; print(tf.__version__)")
    if tf_installed:
        print(f"[OK] TensorFlow {tf_version}")
    else:
        print("[MISSING]")
    
    # Check Keras
    print("Checking Keras...", end=" ")
    keras_installed, keras_version = check_package("Keras", "import keras; print(keras.__version__)")
    if keras_installed:
        print(f"[OK] Keras {keras_version}")
    else:
        print("[MISSING]")
    
    # Check tf-keras
    print("Checking tf-keras...", end=" ")
    tfkeras_installed, _ = check_package("tf-keras", "import tf_keras; print('Available')")
    if tfkeras_installed:
        print("[OK] tf-keras Available")
    else:
        print("[MISSING]")
    
    # Check sentence-transformers
    print("Checking sentence-transformers...", end=" ")
    st_installed, _ = check_package("sentence-transformers", "from sentence_transformers import SentenceTransformer; print('Available')")
    if st_installed:
        print("[OK] sentence-transformers Available")
    else:
        print("[MISSING]")
    
    # Install missing dependencies
    print("\n[INSTALL] Installing missing dependencies...")
    print("-" * 70)
    
    installation_errors = []
    
    # Install TensorFlow
    if not tf_installed:
        print("\n[1/3] Installing TensorFlow...")
        print("  (This may take several minutes...)")
        success, stderr = install_package("tensorflow", show_progress=False)
        if success:
            print("  [OK] TensorFlow installed successfully")
        else:
            error_msg = f"TensorFlow installation failed"
            if stderr:
                error_msg += f": {stderr[:200]}"
            print(f"  [ERROR] {error_msg}")
            installation_errors.append("TensorFlow")
    else:
        print("\n[SKIP] TensorFlow already installed")
    
    # Install/Upgrade Keras
    if not keras_installed:
        print("\n[2/3] Installing Keras...")
        success, stderr = install_package("keras", show_progress=False)
        if success:
            print("  [OK] Keras installed successfully")
        else:
            error_msg = f"Keras installation failed"
            if stderr:
                error_msg += f": {stderr[:200]}"
            print(f"  [ERROR] {error_msg}")
            installation_errors.append("Keras")
    else:
        print("\n[2/3] Upgrading Keras (if needed)...")
        success, stderr = install_package("keras", upgrade=True, show_progress=False)
        if success:
            print("  [OK] Keras check complete")
        else:
            print(f"  [WARNING] Keras upgrade had issues: {stderr[:200] if stderr else 'Unknown error'}")
    
    # Install tf-keras
    if not tfkeras_installed:
        print("\n[3/3] Installing tf-keras (for Keras 3 compatibility)...")
        success, stderr = install_package("tf-keras", show_progress=False)
        if success:
            print("  [OK] tf-keras installed successfully")
        else:
            error_msg = f"tf-keras installation failed"
            if stderr:
                error_msg += f": {stderr[:200]}"
            print(f"  [ERROR] {error_msg}")
            installation_errors.append("tf-keras")
    else:
        print("\n[SKIP] tf-keras already installed")
    
    # Final Verification
    print("\n" + "=" * 70)
    print("[VERIFY] Final verification...")
    print("-" * 70)
    
    all_good = True
    
    # Re-check TensorFlow
    print("Verifying TensorFlow...", end=" ")
    tf_final, tf_ver = check_package("TensorFlow", "import tensorflow as tf; print(tf.__version__)")
    if tf_final:
        print(f"[OK] TensorFlow {tf_ver}")
    else:
        print("[ERROR] TensorFlow not available")
        all_good = False
    
    # Re-check Keras
    print("Verifying Keras...", end=" ")
    keras_final, keras_ver = check_package("Keras", "import keras; print(keras.__version__)")
    if keras_final:
        print(f"[OK] Keras {keras_ver}")
    else:
        print("[ERROR] Keras not available")
        all_good = False
    
    # Re-check tf-keras
    print("Verifying tf-keras...", end=" ")
    tfkeras_final, _ = check_package("tf-keras", "import tf_keras; print('Available')")
    if tfkeras_final:
        print("[OK] tf-keras Available")
    else:
        print("[WARNING] tf-keras not available (may not be critical)")
    
    # Re-check sentence-transformers
    print("Verifying sentence-transformers...", end=" ")
    st_final, _ = check_package("sentence-transformers", "from sentence_transformers import SentenceTransformer; print('Available')")
    if st_final:
        print("[OK] sentence-transformers Available")
    else:
        print("[WARNING] sentence-transformers may still have issues")
        all_good = False
    
    # Summary
    print("\n" + "=" * 70)
    if all_good:
        print("[SUCCESS] All critical dependencies are available!")
        print("You can now run: python test_embedding_with_chunks.py")
        exit_code = 0
    else:
        print("[WARNING] Some dependencies may need attention")
        if installation_errors:
            print(f"  Installation errors: {', '.join(installation_errors)}")
        print("You can still try running: python test_embedding_with_chunks.py")
        print("The test will show which features work and which don't.")
        exit_code = 1
    print("=" * 70)
    return exit_code

if __name__ == "__main__":
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n[INFO] Installation cancelled by user")
        sys.exit(130)  # Standard exit code for Ctrl+C
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

