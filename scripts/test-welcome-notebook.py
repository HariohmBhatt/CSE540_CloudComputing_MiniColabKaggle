#!/usr/bin/env python3
"""
Simple test script to validate welcome notebook creation
This can be run independently or as part of the test suite
"""

import os
import sys
import json
import tempfile
from pathlib import Path

def test_welcome_notebook_creation():
    """Test the welcome notebook creation process"""

    print("🧪 Testing Welcome Notebook Creation")
    print("=" * 40)

    # Create temporary directory
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # Change to the user-notebook directory to run the script
        user_notebook_dir = Path(__file__).parent.parent / "images" / "user-notebook"
        original_cwd = os.getcwd()

        try:
            os.chdir(user_notebook_dir)

            # Mock the open function to write to our temp directory instead
            import builtins
            original_open = builtins.open
            welcome_path = temp_path / "welcome.ipynb"

            def mock_open(file_path, mode='r', *args, **kwargs):
                if '/home/jovyan/welcome.ipynb' in str(file_path):
                    return original_open(welcome_path, mode, *args, **kwargs)
                return original_open(file_path, mode, *args, **kwargs)

            builtins.open = mock_open

            try:
                # Execute the create_welcome.py script
                exec(open('create_welcome.py').read(), globals())

                print("✅ Welcome notebook created successfully")
            finally:
                # Restore original open function
                builtins.open = original_open

            # Validate the created notebook
            with open(welcome_path, 'r') as f:
                created_notebook = json.load(f)

            # Basic validation
            assert 'cells' in created_notebook
            assert 'metadata' in created_notebook
            assert created_notebook['nbformat'] == 4
            assert len(created_notebook['cells']) == 1

            cell = created_notebook['cells'][0]
            assert cell['cell_type'] == 'markdown'

            # Check content
            content = ''.join(cell['source'])
            assert 'Welcome to Mini-Colab' in content
            assert 'MinIO access' in content
            assert '2 cores' in content
            assert '8 GB' in content

            print("✅ Welcome notebook content validation passed")

            # Print file size
            file_size = welcome_path.stat().st_size
            print(f"📁 Created notebook file: {file_size} bytes")

            return True

        except Exception as e:
            print(f"❌ Test failed: {e}")
            return False

        finally:
            os.chdir(original_cwd)

def test_dockerfile_validation():
    """Test that the Dockerfile is valid"""

    print("\n🧪 Testing Dockerfile Validation")
    print("=" * 40)

    user_notebook_dir = Path(__file__).parent.parent / "images" / "user-notebook"
    dockerfile_path = user_notebook_dir / "Dockerfile"

    if not dockerfile_path.exists():
        print("❌ Dockerfile not found")
        return False

    try:
        with open(dockerfile_path, 'r') as f:
            content = f.read()

        # Check for required components
        required_components = [
            'FROM jupyter/datascience-notebook',
            'boto3',
            'minio',
            'create_welcome.py',
            'MINIO_ENDPOINT',
            'mkdir -p /home/jovyan'
        ]

        for component in required_components:
            if component not in content:
                print(f"❌ Missing component: {component}")
                return False

        print("✅ Dockerfile validation passed")
        return True

    except Exception as e:
        print(f"❌ Dockerfile validation failed: {e}")
        return False

def main():
    """Main test function"""

    print("Welcome Notebook Test Suite")
    print("===========================")

    results = []

    # Test welcome notebook creation
    results.append(("Welcome Notebook Creation", test_welcome_notebook_creation()))

    # Test Dockerfile validation
    results.append(("Dockerfile Validation", test_dockerfile_validation()))

    # Summary
    print("\n" + "=" * 40)
    print("TEST SUMMARY")
    print("=" * 40)

    all_passed = True
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{status}: {test_name}")
        if not result:
            all_passed = False

    if all_passed:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠️  Some tests failed.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
