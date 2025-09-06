#!/usr/bin/env python3
"""
Test runner for smart grouping system.

Runs all unit, integration, and performance tests for the grouping feature.
"""

import sys
import unittest
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

def run_tests(test_type="all"):
    """
    Run tests based on type.
    
    Args:
        test_type: Type of tests to run (all, unit, integration, performance)
    """
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    if test_type in ["all", "unit"]:
        print("\n" + "="*60)
        print("Running Unit Tests")
        print("="*60)
        
        # Load unit tests
        unit_tests = loader.discover('tests/unit', pattern='test_*.py')
        suite.addTests(unit_tests)
    
    if test_type in ["all", "integration"]:
        print("\n" + "="*60)
        print("Running Integration Tests")
        print("="*60)
        
        # Load integration tests
        integration_tests = loader.discover('tests/integration', pattern='test_*.py')
        suite.addTests(integration_tests)
    
    if test_type in ["all", "performance"]:
        print("\n" + "="*60)
        print("Running Performance Tests")
        print("="*60)
        
        # Load performance tests
        performance_tests = loader.discover('tests/performance', pattern='test_*.py')
        suite.addTests(performance_tests)
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")
    
    if result.wasSuccessful():
        print("\n✅ All tests passed!")
        return 0
    else:
        print("\n❌ Some tests failed!")
        return 1


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Run smart grouping tests")
    parser.add_argument(
        "--type",
        choices=["all", "unit", "integration", "performance"],
        default="all",
        help="Type of tests to run"
    )
    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Run with coverage report"
    )
    
    args = parser.parse_args()
    
    # Set environment variables for testing
    os.environ["ENABLE_SMART_GROUPING"] = "true"
    os.environ["TESTING"] = "true"
    
    if args.coverage:
        try:
            import coverage
            
            # Start coverage
            cov = coverage.Coverage(source=['src/core/grouping'])
            cov.start()
            
            # Run tests
            exit_code = run_tests(args.type)
            
            # Stop coverage and report
            cov.stop()
            cov.save()
            
            print("\n" + "="*60)
            print("Coverage Report")
            print("="*60)
            cov.report()
            
            # Generate HTML report
            cov.html_report(directory='htmlcov')
            print("\nHTML coverage report generated in htmlcov/")
            
            return exit_code
            
        except ImportError:
            print("Coverage module not installed. Run: pip install coverage")
            print("Running tests without coverage...")
            return run_tests(args.type)
    else:
        return run_tests(args.type)


if __name__ == "__main__":
    sys.exit(main())