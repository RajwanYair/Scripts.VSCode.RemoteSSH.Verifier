"""
Unified Test Runner for VSCode Remote SSH Manager.

Runs all tests with coverage reporting, parallel execution, and detailed output.
Following Universal Project Enhancement Specification v11.0.0 - Testing requirements.

Features:
- Run all tests or specific test suites
- Coverage reporting with configurable thresholds
- Parallel execution for faster testing
- Detailed HTML and terminal reports
- CI/CD integration support
- Test result summaries

Usage:
    python tests/test_runner.py                    # Run all tests
    python tests/test_runner.py --unit             # Run only unit tests
    python tests/test_runner.py --integration      # Run only integration tests
    python tests/test_runner.py --coverage         # Run with coverage report
    python tests/test_runner.py --parallel         # Run tests in parallel
    python tests/test_runner.py --verbose          # Verbose output
"""

import sys
import os
import argparse
from pathlib import Path
import subprocess

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))


def run_pytest(args):
    """
    Run pytest with specified arguments.
    
    Args:
        args: List of pytest arguments
        
    Returns:
        Exit code from pytest
    """
    cmd = [sys.executable, '-m', 'pytest'] + args
    
    print("=" * 70)
    print(f"Running: {' '.join(cmd)}")
    print("=" * 70)
    print()
    
    result = subprocess.run(cmd, cwd=PROJECT_ROOT)
    return result.returncode


def run_all_tests(verbose=False, coverage=False, parallel=False, html_report=False):
    """
    Run all tests with specified options.
    
    Args:
        verbose: Enable verbose output
        coverage: Enable coverage reporting
        parallel: Enable parallel execution
        html_report: Generate HTML coverage report
        
    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    args = ['tests/']
    
    # Add verbose flag
    if verbose:
        args.append('-v')
        args.append('-s')  # Don't capture output
    
    # Add coverage flags
    if coverage:
        args.extend([
            '--cov=src',
            '--cov-report=term-missing',
        ])
        
        if html_report:
            args.append('--cov-report=html')
    
    # Add parallel execution
    if parallel:
        args.extend(['-n', 'auto'])  # Requires pytest-xdist
    
    # Add other useful flags
    args.extend([
        '--tb=short',  # Shorter traceback format
        '--strict-markers',  # Strict marker checking
    ])
    
    return run_pytest(args)


def run_unit_tests(verbose=False, coverage=False):
    """
    Run only unit tests.
    
    Args:
        verbose: Enable verbose output
        coverage: Enable coverage reporting
        
    Returns:
        Exit code
    """
    args = [
        'tests/test_platform_detector.py',
        'tests/test_ssh_config_parser.py',
        'tests/test_settings_updater.py',
        'tests/test_ssh_manager.py',
    ]
    
    if verbose:
        args.append('-v')
    
    if coverage:
        args.extend([
            '--cov=src',
            '--cov-report=term-missing',
        ])
    
    return run_pytest(args)


def run_cli_tests(verbose=False, coverage=False):
    """
    Run CLI tests.
    
    Args:
        verbose: Enable verbose output
        coverage: Enable coverage reporting
        
    Returns:
        Exit code
    """
    args = ['tests/test_cli.py']
    
    if verbose:
        args.append('-v')
    
    if coverage:
        args.extend([
            '--cov=src.cli',
            '--cov-report=term-missing',
        ])
    
    return run_pytest(args)


def run_gui_tests(verbose=False, coverage=False):
    """
    Run GUI tests (desktop and web).
    
    Args:
        verbose: Enable verbose output
        coverage: Enable coverage reporting
        
    Returns:
        Exit code
    """
    args = [
        'tests/test_gui_desktop.py',
        'tests/test_gui_web.py',
    ]
    
    if verbose:
        args.append('-v')
    
    if coverage:
        args.extend([
            '--cov=src.gui',
            '--cov-report=term-missing',
        ])
    
    return run_pytest(args)


def run_integration_tests(verbose=False):
    """
    Run integration tests.
    
    Args:
        verbose: Enable verbose output
        
    Returns:
        Exit code
    """
    args = ['tests/test_integration.py']
    
    if verbose:
        args.append('-v')
    
    # Integration tests don't need coverage (already covered by unit tests)
    
    return run_pytest(args)


def run_cross_platform_tests(verbose=False):
    """
    Run cross-platform tests.
    
    Args:
        verbose: Enable verbose output
        
    Returns:
        Exit code
    """
    args = ['tests/test_cross_platform.py']
    
    if verbose:
        args.append('-v')
    
    return run_pytest(args)


def check_coverage_threshold(threshold=90):
    """
    Check if coverage meets minimum threshold.
    
    Args:
        threshold: Minimum coverage percentage (default: 90)
        
    Returns:
        True if coverage meets threshold, False otherwise
    """
    # Run pytest with coverage and capture output
    args = [
        'tests/',
        '--cov=src',
        '--cov-report=term-missing',
        '--cov-report=json',
        '-q',  # Quiet mode
    ]
    
    result = run_pytest(args)
    
    if result != 0:
        return False
    
    # Read coverage report
    coverage_file = PROJECT_ROOT / '.coverage.json'
    if not coverage_file.exists():
        coverage_file = PROJECT_ROOT / 'coverage.json'
    
    if coverage_file.exists():
        import json
        with open(coverage_file) as f:
            coverage_data = json.load(f)
            total_coverage = coverage_data.get('totals', {}).get('percent_covered', 0)
            
            print()
            print("=" * 70)
            print(f"Total Coverage: {total_coverage:.2f}%")
            print(f"Threshold: {threshold}%")
            
            if total_coverage >= threshold:
                print("[OK] Coverage threshold met!")
                print("=" * 70)
                return True
            else:
                print("[FAIL] Coverage below threshold!")
                print("=" * 70)
                return False
    
    print("Warning: Could not find coverage report")
    return False


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(
        description='VSCode Remote SSH Manager - Test Runner',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          Run all tests
  %(prog)s --unit                   Run only unit tests
  %(prog)s --cli                    Run CLI tests
  %(prog)s --gui                    Run GUI tests
  %(prog)s --integration            Run integration tests
  %(prog)s --cross-platform         Run cross-platform tests
  %(prog)s --coverage               Run with coverage report
  %(prog)s --parallel               Run tests in parallel
  %(prog)s --verbose                Verbose output
  %(prog)s --html                   Generate HTML coverage report
  %(prog)s --check-coverage 90      Check coverage meets 90% threshold
        """
    )
    
    # Test selection
    test_group = parser.add_mutually_exclusive_group()
    test_group.add_argument(
        '--all',
        action='store_true',
        help='Run all tests (default)'
    )
    test_group.add_argument(
        '--unit',
        action='store_true',
        help='Run only unit tests'
    )
    test_group.add_argument(
        '--cli',
        action='store_true',
        help='Run CLI tests'
    )
    test_group.add_argument(
        '--gui',
        action='store_true',
        help='Run GUI tests (desktop and web)'
    )
    test_group.add_argument(
        '--integration',
        action='store_true',
        help='Run integration tests'
    )
    test_group.add_argument(
        '--cross-platform',
        action='store_true',
        help='Run cross-platform tests'
    )
    
    # Options
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output'
    )
    parser.add_argument(
        '-c', '--coverage',
        action='store_true',
        help='Enable coverage reporting'
    )
    parser.add_argument(
        '-p', '--parallel',
        action='store_true',
        help='Run tests in parallel (requires pytest-xdist)'
    )
    parser.add_argument(
        '--html',
        action='store_true',
        help='Generate HTML coverage report'
    )
    parser.add_argument(
        '--check-coverage',
        type=int,
        metavar='THRESHOLD',
        help='Check coverage meets threshold (e.g., 90 for 90%%)'
    )
    parser.add_argument(
        '--fast',
        action='store_true',
        help='Run fast tests only (skip slow integration tests)'
    )
    
    args = parser.parse_args()
    
    # Display banner
    print()
    print("=" * 70)
    print("VSCode Remote SSH Manager - Test Suite")
    print("=" * 70)
    print()
    
    # Check if pytest is available
    try:
        import pytest
    except ImportError:
        print("Error: pytest is not installed", file=sys.stderr)
        print("Install with: pip install pytest pytest-cov pytest-xdist", file=sys.stderr)
        return 1
    
    # Check for parallel execution dependency
    if args.parallel:
        try:
            import xdist
        except ImportError:
            print("Warning: pytest-xdist not installed, parallel execution disabled")
            print("Install with: pip install pytest-xdist")
            args.parallel = False
    
    # Run appropriate test suite
    exit_code = 0
    
    if args.unit:
        print("Running unit tests...")
        exit_code = run_unit_tests(args.verbose, args.coverage)
    elif args.cli:
        print("Running CLI tests...")
        exit_code = run_cli_tests(args.verbose, args.coverage)
    elif args.gui:
        print("Running GUI tests...")
        exit_code = run_gui_tests(args.verbose, args.coverage)
    elif args.integration:
        print("Running integration tests...")
        exit_code = run_integration_tests(args.verbose)
    elif args.cross_platform:
        print("Running cross-platform tests...")
        exit_code = run_cross_platform_tests(args.verbose)
    else:
        # Run all tests
        print("Running all tests...")
        exit_code = run_all_tests(
            verbose=args.verbose,
            coverage=args.coverage,
            parallel=args.parallel,
            html_report=args.html
        )
    
    # Check coverage threshold if requested
    if args.check_coverage and exit_code == 0:
        print()
        print("Checking coverage threshold...")
        if not check_coverage_threshold(args.check_coverage):
            exit_code = 1
    
    # Display final summary
    print()
    print("=" * 70)
    if exit_code == 0:
        print("[OK] All tests passed!")
    else:
        print("[FAIL] Some tests failed")
    print("=" * 70)
    print()
    
    # Generate HTML report message
    if args.html and args.coverage:
        html_report_path = PROJECT_ROOT / 'htmlcov' / 'index.html'
        print(f"HTML coverage report: {html_report_path}")
        print()
    
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
