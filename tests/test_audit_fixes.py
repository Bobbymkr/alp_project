"""
Test suite for ALP Audit Fixes
Tests the critical fixes from the technical audit report:
- get_pending_files() implementation
- generate_report() implementation
- /documents API endpoint
- Port configuration consistency
- Security configurations
"""

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class TestGetPendingFiles(unittest.TestCase):
    """Test get_pending_files() method implementation."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = {
            "paths": {"new_books_dir": "test_data/new_books"},
            "ingestion": {"max_file_size_mb": 100, "skip_existing": True},
        }
        self.logger = MagicMock()

    @patch("src.utils.main.calculate_file_hash")
    @patch("src.utils.main.validate_pdf_file")
    @patch("os.path.getsize")
    @patch("glob.glob")
    @patch("os.path.exists")
    def test_get_pending_files_empty_directory(self, mock_exists, mock_glob, mock_getsize, mock_validate, mock_hash):
        """Test with no PDF files in directory."""
        mock_exists.return_value = True
        mock_glob.return_value = []

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)
        pending = orchestrator.get_pending_files()

        self.assertEqual(len(pending), 0)
        self.logger.info.assert_called()

    @patch("glob.glob")
    @patch("os.path.exists")
    @patch("os.makedirs")
    def test_get_pending_files_creates_directory(self, mock_makedirs, mock_exists, mock_glob):
        """Test directory creation when it doesn't exist."""
        mock_exists.return_value = False
        mock_glob.return_value = []

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)
        pending = orchestrator.get_pending_files()

        mock_makedirs.assert_called_once()
        self.assertEqual(len(pending), 0)

    @patch("src.utils.main.calculate_file_hash")
    @patch("src.utils.main.validate_pdf_file")
    @patch("os.path.getsize")
    @patch("glob.glob")
    @patch("os.path.exists")
    def test_get_pending_files_skips_duplicates(
        self, mock_exists, mock_glob, mock_getsize, mock_validate, mock_hash
    ):
        """Test duplicate checking when skip_existing is enabled."""
        mock_exists.return_value = True
        mock_glob.return_value = ["test.pdf", "duplicate.pdf"]
        mock_getsize.return_value = 1024 * 1024  # 1MB
        mock_validate.return_value = True
        mock_hash.return_value = "abc123"

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)

        # Mock chromadb_manager to indicate duplicate
        orchestrator.chromadb_manager.check_duplicate = Mock(
            side_effect=[False, True]  # First not duplicate, second is
        )

        pending = orchestrator.get_pending_files()

        # Should only have one file (duplicate skipped)
        self.assertEqual(len(pending), 1)

    @patch("src.utils.main.validate_pdf_file")
    @patch("os.path.getsize")
    @patch("glob.glob")
    @patch("os.path.exists")
    def test_get_pending_files_skips_oversized(
        self, mock_exists, mock_glob, mock_getsize, mock_validate
    ):
        """Test that files exceeding max size are skipped."""
        mock_exists.return_value = True
        mock_glob.return_value = ["large.pdf", "small.pdf"]
        mock_getsize.side_effect = [
            200 * 1024 * 1024,  # 200MB - too large
            10 * 1024 * 1024,  # 10MB - OK
        ]
        mock_validate.return_value = True

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)
        orchestrator.chromadb_manager.check_duplicate = Mock(return_value=False)

        pending = orchestrator.get_pending_files()

        # Should only have small file
        self.assertEqual(len(pending), 1)


class TestGenerateReport(unittest.TestCase):
    """Test generate_report() method implementation."""

    def setUp(self):
        """Set up test fixtures."""
        self.config = {"paths": {}}
        self.logger = MagicMock()

    @patch("src.utils.main.load_processing_history")
    def test_generate_report_success(self, mock_load_history):
        """Test successful report generation."""
        mock_load_history.return_value = {
            "statistics": {
                "successful": 10,
                "failed": 2,
                "total_chunks_created": 500,
                "total_processing_time_seconds": 120.5,
            }
        }

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)
        orchestrator.chromadb_manager.get_collection_stats = Mock(
            return_value={"document_count": 12}
        )

        report = orchestrator.generate_report()

        self.assertEqual(report.success_count, 10)
        self.assertEqual(report.failure_count, 2)
        self.assertEqual(report.total_files, 12)
        self.assertEqual(report.total_chunks, 500)
        self.assertAlmostEqual(report.processing_time, 120.5)

    @patch("src.utils.main.load_processing_history")
    def test_generate_report_error_handling(self, mock_load_history):
        """Test fail-soft error handling."""
        mock_load_history.side_effect = Exception("Test error")

        from src.ingest import IngestionOrchestrator

        orchestrator = IngestionOrchestrator(self.config, self.logger)

        # Should not raise, returns minimal report
        report = orchestrator.generate_report()

        self.assertEqual(report.success_count, 0)
        self.assertEqual(report.failure_count, 0)


class TestPortConfiguration(unittest.TestCase):
    """Test port configuration consistency."""

    def test_config_yaml_port(self):
        """Test config.yaml has correct port."""
        import yaml

        config_path = project_root / "config.yaml"
        if config_path.exists():
            with open(config_path) as f:
                config = yaml.safe_load(f)

            api_port = config.get("api", {}).get("port")
            self.assertEqual(
                api_port, 8000, "config.yaml should have port 8000"
            )

    def test_env_example_port(self):
        """Test .env.example has correct port."""
        env_path = project_root / ".env.example"
        if env_path.exists():
            with open(env_path) as f:
                content = f.read()

            self.assertIn(
                "API_PORT=8000",
                content,
                ".env.example should specify port 8000",
            )

    def test_frontend_config_port(self):
        """Test frontend/config.js has correct port."""
        config_path = project_root / "frontend" / "config.js"
        if config_path.exists():
            with open(config_path) as f:
                content = f.read()

            self.assertIn(
                "localhost:8000",
                content,
                "frontend/config.js should use port 8000",
            )

    def test_docker_compose_port(self):
        """Test docker-compose.yml has correct port."""
        import yaml

        compose_path = project_root / "docker-compose.yml"
        if compose_path.exists():
            with open(compose_path) as f:
                config = yaml.safe_load(f)

            api_service = config.get("services", {}).get("alp-api", {})
            ports = api_service.get("ports", [])

            # Should have "8000:8000" mapping
            self.assertTrue(
                any("8000:8000" in str(p) for p in ports),
                "docker-compose.yml should map port 8000",
            )


class TestDockerConfiguration(unittest.TestCase):
    """Test Docker configuration fixes."""

    def test_dockerfile_no_duplicate_user(self):
        """Test Dockerfile doesn't have duplicate USER directive."""
        dockerfile_path = project_root / "Dockerfile"
        if dockerfile_path.exists():
            with open(dockerfile_path) as f:
                lines = f.readlines()

            user_lines = [line for line in lines if line.strip() == "USER app"]
            self.assertEqual(
                len(user_lines),
                1,
                "Dockerfile should have exactly one 'USER app' directive",
            )


class TestSecurityConfiguration(unittest.TestCase):
    """Test security configuration improvements."""

    def test_config_yaml_has_security_warning(self):
        """Test config.yaml has security warnings."""
        config_path = project_root / "config.yaml"
        if config_path.exists():
            with open(config_path) as f:
                content = f.read()

            self.assertIn(
                "WARNING",
                content,
                "config.yaml should contain security warnings",
            )
            self.assertIn(
                "PRODUCTION",
                content,
                "config.yaml should warn about production keys",
            )

    def test_frontend_config_has_security_warning(self):
        """Test frontend/config.js has security warnings."""
        config_path = project_root / "frontend" / "config.js"
        if config_path.exists():
            with open(config_path) as f:
                content = f.read()

            self.assertIn(
                "WARNING",
                content,
                "frontend/config.js should contain security warning",
            )
            self.assertIn(
                "PRODUCTION",
                content,
                "frontend/config.js should warn about production",
            )

    def test_env_example_has_key_generation_hint(self):
        """Test .env.example provides key generation guidance."""
        env_path = project_root / ".env.example"
        if env_path.exists():
            with open(env_path) as f:
                content = f.read()

            self.assertIn(
                "secrets",
                content.lower(),
                ".env.example should mention secrets module",
            )
            self.assertIn(
                "CHANGE",
                content,
                ".env.example should warn to change defaults",
            )

    def test_security_checklist_exists(self):
        """Test SECURITY_CHECKLIST.md was created."""
        checklist_path = project_root / "docs" / "SECURITY_CHECKLIST.md"
        self.assertTrue(
            checklist_path.exists(), "SECURITY_CHECKLIST.md should exist"
        )

        if checklist_path.exists():
            with open(checklist_path, encoding="utf-8") as f:
                content = f.read()

            # Verify key sections exist
            self.assertIn("API Key", content)
            self.assertIn("SECRET_KEY", content)
            self.assertIn("Port Configuration", content)
            self.assertIn("Docker Security", content)


class TestAPIEndpoints(unittest.TestCase):
    """Test API endpoint implementations."""

    def test_documents_endpoint_implementation(self):
        """Test /documents endpoint is implemented."""
        # This tests that the placeholder is replaced with real implementation
        from api.app import list_documents_endpoint

        # Check function has implementation (not just 'pass')
        import inspect

        source = inspect.getsource(list_documents_endpoint)
        self.assertNotIn(
            "# Placeholder: get document list not implemented yet",
            source,
            "/documents endpoint should be fully implemented",
        )
        self.assertIn(
            "chromadb",
            source.lower(),
            "/documents should interact with ChromaDB",
        )


def run_audit_tests():
    """Run all audit fix tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestGetPendingFiles))
    suite.addTests(loader.loadTestsFromTestCase(TestGenerateReport))
    suite.addTests(loader.loadTestsFromTestCase(TestPortConfiguration))
    suite.addTests(loader.loadTestsFromTestCase(TestDockerConfiguration))
    suite.addTests(loader.loadTestsFromTestCase(TestSecurityConfiguration))
    suite.addTests(loader.loadTestsFromTestCase(TestAPIEndpoints))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_audit_tests()
    sys.exit(0 if success else 1)
