import unittest

from app.services.file_filter import contains_credentials, filter_repository_files


class FileFilterTests(unittest.TestCase):
    def test_excludes_credentials_keys_lockfiles_and_build_output(self):
        paths = [
            ".env.production",
            "config/credentials.json",
            "config/api_secrets.json",
            "secrets/prod.yaml",
            "certs/server.pem",
            "keys/deploy.key",
            ".ssh/id_ed25519",
            "terraform/prod.tfstate.backup",
            "node_modules/pkg/index.js",
            "Node_Modules/pkg/index.js",
            "target/release/app",
            "Cargo.lock",
            "poetry.lock",
            "package-lock.json",
            "src/main.py",
            "package.json",
        ]
        tree = [
            {"type": "blob", "path": path, "sha": str(index), "size": 32}
            for index, path in enumerate(paths)
        ]

        filtered = filter_repository_files(tree)

        self.assertEqual(
            [item["path"] for item in filtered],
            ["src/main.py", "package.json"],
        )

    def test_keeps_supported_source_files_and_ignores_symlinks(self):
        tree = [
            {"type": "blob", "path": "src/main.py", "sha": "a", "size": 32},
            {"type": "blob", "path": "src/link.py", "mode": "120000", "sha": "b", "size": 8},
        ]

        filtered = filter_repository_files(tree)

        self.assertEqual([item["path"] for item in filtered], ["src/main.py"])

    def test_detects_private_keys_and_embedded_credentials(self):
        self.assertTrue(contains_credentials("-----BEGIN PRIVATE KEY-----"))
        self.assertTrue(contains_credentials("api_key = 'synthetic-secret-value-123'"))
        self.assertFalse(contains_credentials("api_key = os.getenv('API_KEY')"))


if __name__ == "__main__":
    unittest.main()
