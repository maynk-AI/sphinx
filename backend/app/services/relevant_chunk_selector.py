
from app.schemas.interview import QuestionCategory
from app.services.chunk_retrieval import RepositoryChunk


MAX_CONTEXT_CHARS = 30000


CATEGORY_RULES = {
    "project_specific": {
        "path": [
            "main.py",
            "app/",
            "src/",
            "routes",
            "services",
            "models",
            "config",
            "schema",
            "readme",
            "package.json",
        ],
        "content": [
            "router",
            "endpoint",
            "api",
            "database",
            "repository",
            "service",
            "architecture",
        ],
    },

    "technical_fundamentals": {
        "path": [
            "utils",
            "helpers",
            "lib",
            "services",
            "models",
        ],
        "content": [
            "def ",
            "class ",
            "async def ",
            "algorithm",
            "recursion",
            "inheritance",
            "polymorphism",
        ],
    },

    "code_reasoning": {
        "path": [
            "services",
            "utils",
            "helpers",
            "lib",
            "core",
        ],
        "content": [
            "def ",
            "async def ",
            "return ",
            "if ",
            "for ",
            "while ",
            "try:",
            "except ",
        ],
    },

    "debugging": {
        "path": [
            "services",
            "routes",
            "api",
            "core",
            "middleware",
        ],
        "content": [
            "try:",
            "except ",
            "raise ",
            "assert ",
            "validation",
            "error",
            "exception",
        ],
    },

    "internship_readiness": {
        "path": [
            "auth",
            "security",
            "database",
            "models",
            "routes",
            "api",
            "config",
            "tests",
        ],
        "content": [
            "authentication",
            "authorization",
            "validation",
            "transaction",
            "commit(",
            "rollback(",
            "logging",
            "security",
        ],
    },
}


def score_chunk(
    chunk: RepositoryChunk,
    category: QuestionCategory,
) -> int:
    rules = CATEGORY_RULES[category]

    file_path = chunk["file_path"].lower()
    content = chunk["content"].lower()

    score = 0

    # File-path relevance
    for keyword in rules["path"]:
        if keyword in file_path:
            score += 5

    # Code-content relevance
    for keyword in rules["content"]:
        if keyword in content:
            score += 2

    # Debugging bonus for chunks with parser errors
    if category == "debugging" and chunk["has_errors"]:
        score += 5

    return score


def select_relevant_chunks(
    chunks: list[RepositoryChunk],
    category: QuestionCategory,
) -> list[RepositoryChunk]:

    ranked_chunks = sorted(
        chunks,
        key=lambda chunk: score_chunk(chunk, category),
        reverse=True,
    )

    selected_chunks:list[RepositoryChunk] = []
    total_chars = 0

    for chunk in ranked_chunks:
        formatted_chunk = (
            f"File: {chunk['file_path']}\n"
            f"Code:\n{chunk['content']}"
        )

        chunk_size = len(formatted_chunk) + 2

        # Skip chunks that exceed the remaining budget
        if total_chars + chunk_size > MAX_CONTEXT_CHARS:
            continue

        selected_chunks.append(chunk)
        total_chars += chunk_size

    return selected_chunks
