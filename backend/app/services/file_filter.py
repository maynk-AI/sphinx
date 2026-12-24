import re
from pathlib import PurePosixPath

IGNORED_DIRECTORIES = {
    "node_modules",
    ".git",
    ".next",
    ".output",
    ".turbo",
    ".cache",
    ".aws",
    ".ssh",
    ".gnupg",
    ".kube",
    "secrets",
    "credentials",
    "dist",
    "build",
    "out",
    "target",
    "vendor",
    "__pycache__",
    ".venv",
    "venv",
    "coverage",
    "bower_components",
    "storybook-static",
}

IGNORED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
    ".mp4", ".mp3", ".wav",
    ".pdf", ".zip", ".tar", ".gz",
    ".exe", ".dll", ".so", ".dylib",
    ".bin", ".class", ".jar", ".war", ".wasm",
    ".o", ".a", ".lib", ".db", ".sqlite", ".sqlite3",
    ".pyc",
    ".woff", ".woff2", ".ttf", ".otf",
    ".pem", ".key", ".p12", ".pfx", ".p7b", ".p7c",
    ".p8", ".der", ".crt", ".cer", ".jks", ".keystore",
    ".asc", ".gpg",
    ".tfstate",
}

IGNORED_FILES = {
    "package-lock.json",
    "npm-shrinkwrap.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
    ".terraform.lock.hcl",
    ".npmrc",
    ".pypirc",
    ".netrc",
    ".git-credentials",
    ".dockercfg",
    ".dockerconfigjson",
    "kubeconfig",
    "credentials",
    "credentials.json",
    "service-account.json",
    "application_default_credentials.json",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
    "terraform.tfstate.backup",
}

SENSITIVE_CONTENT_PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    re.compile(
        r"(?im)\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|passwd|authorization)"
        r"\s*[:=]\s*['\"][^'\"\r\n]{8,}['\"]"
    ),
)


def contains_credentials(content: str) -> bool:
    return any(pattern.search(content) for pattern in SENSITIVE_CONTENT_PATTERNS)

def filter_repository_files(tree:list[dict],max_file_size:int=500_000)->list[dict]:
    filtered_files = []

    for item in tree:
        if item.get("type") != "blob":
            continue

        path = PurePosixPath(item["path"])
        lowered_name = path.name.lower()

        if item.get("mode") == "120000":
            continue

        if any(part.lower() in IGNORED_DIRECTORIES for part in path.parts):
            continue

        if lowered_name.startswith(".env"):
            continue

        if lowered_name in IGNORED_FILES or lowered_name.endswith(".tfstate.backup"):
            continue

        if lowered_name.endswith(".lock"):
            continue

        if (
            "secret" in lowered_name
            or "credential" in lowered_name
            or ("private" in lowered_name and ("key" in lowered_name or "cert" in lowered_name))
            or lowered_name.startswith(("api-key", "api_key", "access-token", "access_token"))
        ):
            continue

        if lowered_name.startswith(("service-account-", "firebase-adminsdk-")):
            continue

        if path.suffix.lower() in IGNORED_EXTENSIONS:
            continue

        size = item.get("size")

        if size is not None and size > max_file_size:
            continue

        filtered_files.append(item)

    return filtered_files
