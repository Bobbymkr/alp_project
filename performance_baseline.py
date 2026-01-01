"""
Performance Baseline Measurement Script
Week 2: Establish performance metrics for the ALP system
Version: 1.0
"""

import time
import os
import sys
import psutil
from datetime import datetime
from typing import Dict, Any
import yaml

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from utils import load_config, setup_logging
from security import SecurityManager


def measure_startup_time() -> float:
    """
    Measure system startup time.
    
    Returns:
        Startup time in seconds
    """
    start_time = time.time()
    
    # Simulate startup operations
    config = load_config()
    logger = setup_logging(config)
    security_manager = SecurityManager(config)
    
    end_time = time.time()
    return end_time - start_time


def measure_password_hashing_time(iterations: int = 10) -> Dict[str, float]:
    """
    Measure password hashing performance.
    
    Args:
        iterations: Number of iterations to test
        
    Returns:
        Dictionary with timing statistics
    """
    config = load_config()
    security_manager = SecurityManager(config)
    
    times = []
    test_password = "TestPassword123"
    
    for _ in range(iterations):
        start_time = time.time()
        security_manager.hash_password(test_password)
        end_time = time.time()
        times.append(end_time - start_time)
    
    return {
        'min': min(times),
        'max': max(times),
        'avg': sum(times) / len(times),
        'total': sum(times)
    }


def measure_authentication_time(iterations: int = 10) -> Dict[str, float]:
    """
    Measure authentication performance.
    
    Args:
        iterations: Number of iterations to test
        
    Returns:
        Dictionary with timing statistics
    """
    config = load_config()
    security_manager = SecurityManager(config)
    
    # Create a test password hash
    test_password = "TestPassword123"
    hashed = security_manager.hash_password(test_password)
    
    times = []
    
    for _ in range(iterations):
        start_time = time.time()
        security_manager.verify_password(test_password, hashed)
        end_time = time.time()
        times.append(end_time - start_time)
    
    return {
        'min': min(times),
        'max': max(times),
        'avg': sum(times) / len(times),
        'total': sum(times)
    }


def get_system_info() -> Dict[str, Any]:
    """
    Get system information for baseline context.
    
    Returns:
        Dictionary with system information
    """
    return {
        'cpu_count': psutil.cpu_count(),
        'cpu_percent': psutil.cpu_percent(interval=1),
        'memory_total_gb': round(psutil.virtual_memory().total / (1024**3), 2),
        'memory_available_gb': round(psutil.virtual_memory().available / (1024**3), 2),
        'memory_percent': psutil.virtual_memory().percent,
        'disk_usage_percent': psutil.disk_usage('.').percent,
        'python_version': sys.version.split()[0]
    }


def measure_file_operations() -> Dict[str, float]:
    """
    Measure file I/O performance.
    
    Returns:
        Dictionary with timing statistics
    """
    test_file = "data/.performance_test.tmp"
    test_data = b"x" * (1024 * 1024)  # 1 MB of data
    
    # Measure write time
    start_time = time.time()
    with open(test_file, 'wb') as f:
        f.write(test_data)
    write_time = time.time() - start_time
    
    # Measure read time
    start_time = time.time()
    with open(test_file, 'rb') as f:
        _ = f.read()
    read_time = time.time() - start_time
    
    # Cleanup
    os.remove(test_file)
    
    return {
        'write_1mb_seconds': write_time,
        'read_1mb_seconds': read_time,
        'write_speed_mbps': 1.0 / write_time if write_time > 0 else 0,
        'read_speed_mbps': 1.0 / read_time if read_time > 0 else 0
    }


def run_baseline_tests() -> Dict[str, Any]:
    """
    Run all baseline performance tests.
    
    Returns:
        Dictionary with all test results
    """
    print("=" * 80)
    print("ALP PERFORMANCE BASELINE MEASUREMENT")
    print("Week 2: Security Hardening Phase")
    print("=" * 80)
    print()
    
    results = {
        'timestamp': datetime.now().isoformat(),
        'system_info': {},
        'performance': {}
    }
    
    # System Information
    print("📊 Gathering System Information...")
    results['system_info'] = get_system_info()
    print(f"   CPU Cores: {results['system_info']['cpu_count']}")
    print(f"   Memory: {results['system_info']['memory_available_gb']} GB available")
    print(f"   Python: {results['system_info']['python_version']}")
    print()
    
    # Startup Time
    print("⏱️  Measuring Startup Time...")
    startup_time = measure_startup_time()
    results['performance']['startup_seconds'] = round(startup_time, 4)
    print(f"   Startup Time: {startup_time:.4f} seconds")
    print()
    
    # Password Hashing
    print("🔐 Measuring Password Hashing Performance (10 iterations)...")
    hash_times = measure_password_hashing_time(10)
    results['performance']['password_hashing'] = hash_times
    print(f"   Average: {hash_times['avg']:.4f} seconds")
    print(f"   Min: {hash_times['min']:.4f} seconds")
    print(f"   Max: {hash_times['max']:.4f} seconds")
    print()
    
    # Authentication
    print("🔑 Measuring Authentication Performance (10 iterations)...")
    auth_times = measure_authentication_time(10)
    results['performance']['authentication'] = auth_times
    print(f"   Average: {auth_times['avg']:.4f} seconds")
    print(f"   Min: {auth_times['min']:.4f} seconds")
    print(f"   Max: {auth_times['max']:.4f} seconds")
    print()
    
    # File Operations
    print("📁 Measuring File I/O Performance...")
    file_ops = measure_file_operations()
    results['performance']['file_operations'] = file_ops
    print(f"   Write (1MB): {file_ops['write_1mb_seconds']:.4f} seconds")
    print(f"   Read (1MB): {file_ops['read_1mb_seconds']:.4f} seconds")
    print()
    
    return results


def save_baseline_results(results: Dict[str, Any]) -> None:
    """
    Save baseline results to file.
    
    Args:
        results: Test results to save
    """
    output_file = "logs/performance_baseline.yaml"
    
    # Ensure logs directory exists
    os.makedirs("logs", exist_ok=True)
    
    with open(output_file, 'w') as f:
        yaml.dump(results, f, default_flow_style=False)
    
    print(f"✅ Baseline results saved to: {output_file}")


def print_summary(results: Dict[str, Any]) -> None:
    """
    Print a summary of baseline results.
    
    Args:
        results: Test results to summarize
    """
    print()
    print("=" * 80)
    print("BASELINE SUMMARY")
    print("=" * 80)
    
    perf = results['performance']
    
    # Check against target performance
    targets = {
        'startup_seconds': 10.0,  # Target: < 10 seconds
        'password_hashing_avg': 0.5,  # Target: < 0.5 seconds
        'authentication_avg': 0.5  # Target: < 0.5 seconds
    }
    
    print("\n📈 Performance vs Targets:")
    print(f"   Startup Time: {perf['startup_seconds']:.4f}s (Target: < {targets['startup_seconds']}s)")
    if perf['startup_seconds'] < targets['startup_seconds']:
        print("   ✅ PASS")
    else:
        print("   ⚠️  NEEDS OPTIMIZATION")
    
    print(f"\n   Password Hashing: {perf['password_hashing']['avg']:.4f}s (Target: < {targets['password_hashing_avg']}s)")
    if perf['password_hashing']['avg'] < targets['password_hashing_avg']:
        print("   ✅ PASS")
    else:
        print("   ⚠️  NEEDS OPTIMIZATION")
    
    print(f"\n   Authentication: {perf['authentication']['avg']:.4f}s (Target: < {targets['authentication_avg']}s)")
    if perf['authentication']['avg'] < targets['authentication_avg']:
        print("   ✅ PASS")
    else:
        print("   ⚠️  NEEDS OPTIMIZATION")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    try:
        # Run baseline tests
        results = run_baseline_tests()
        
        # Save results
        save_baseline_results(results)
        
        # Print summary
        print_summary(results)
        
        print("\n✅ Performance baseline measurement complete!")
        
    except Exception as e:
        print(f"\n❌ Error during baseline measurement: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

