import os
import sys
import unittest
import sqlite3
from pathlib import Path

# Dynamically locate the project root directory
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

# Import the core functional engines we need to test
from src.core.scanner import calculate_sha256, register_file, scan_file, delete_file
import src.database.database as db

class TestIntegrityGuardCore(unittest.TestCase):

    def setUp(self):
        """Runs before every single test. Sets up a clean temporary test database environment."""
        self.test_db_path = "test_integrity.db"
        self.old_db_path = db.DB_PATH
        db.DB_PATH = self.test_db_path
        
        # Build clean temporary tables for isolated validation
        db.create_tables()
        
        # Create a mock target asset file to monitor
        self.mock_file = "test_target_asset.txt"
        with open(self.mock_file, "w") as f:
            f.write("Baseline Secure System Configuration Parameters")

    def tearDown(self):
        """Runs after every single test. Wipes clean all temporary file modifications from disk."""
        # Restore the primary production database pointer configurations
        db.DB_PATH = self.old_db_path
        
        # Safely delete temporary files if they still exist on disk
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
        if os.path.exists(self.mock_file):
            os.remove(self.mock_file)

    def test_calculate_sha256_valid_file(self):
        """Verifies that the hashing engine correctly computes a non-empty SHA-256 string."""
        file_hash = calculate_sha256(self.mock_file)
        self.assertEqual(len(file_hash), 64)  # Valid SHA-256 hex digests are exactly 64 characters long
        self.assertIsNotNone(file_hash)

    def test_calculate_sha256_missing_file(self):
        """Verifies that the hashing engine returns an empty string cleanly if a file path doesn't exist."""
        file_hash = calculate_sha256("non_existent_file.xyz")
        self.assertEqual(file_hash, "")

    def test_file_registration_lifecycle(self):
        """Verifies that an asset registers into the baseline system scope successfully."""
        registration_success = register_file(self.mock_file)
        self.assertTrue(registration_success)

        # Cross-verify database insertion state integrity
        conn = db.connect_database()
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM monitored_files WHERE file_path = ?", (str(Path(self.mock_file).resolve()),))
        row = cursor.fetchone()
        conn.close()
        
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "Safe")

    def test_scan_integrity_tamper_detection(self):
        """Simulates a file tamper event and verifies the engine flags it as Corrupted."""
        # 1. Register the asset
        register_file(self.mock_file)
        
        # 2. Simulate an unauthorized modification event
        with open(self.mock_file, "a") as f:
            f.write("\n[!] Malicious Payload Injected Here")
            
        # 3. Trigger validation sweep
        scan_results = scan_file(self.mock_file)
        self.assertEqual(scan_results["status"], "Corrupted")
        self.assertEqual(scan_results["message"], "File modification detected!")

    def test_delete_monitored_file(self):
        """Verifies that deleting an asset correctly removes it from the monitoring scope."""
        register_file(self.mock_file)
        delete_success = delete_file(self.mock_file)
        self.assertTrue(delete_success)

        # Confirm the asset row no longer exists in the tracking database
        conn = db.connect_database()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM monitored_files WHERE file_path = ?", (str(Path(self.mock_file).resolve()),))
        row = cursor.fetchone()
        conn.close()
        
        self.assertIsNone(row)

if __name__ == '__main__':
    unittest.main()
