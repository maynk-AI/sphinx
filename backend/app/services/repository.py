
from app.services.file_filter import filter_repository_files
from app.services.github import get_repository_file_content, get_repository_tree

from app.services.code_parser import parse_source_file
from app.services.code_chunker import chunk_parsed_file

async def process_repository_files(
        installation_id:int,
        owner:str,
        repo:str,
        branch:str
    ) -> list[dict]:

    tree_data = await get_repository_tree(installation_id,owner,repo,branch,)

    if tree_data.get("truncated"):
        raise ValueError("GitHub returned an incomplete repository tree")

    filtered_files = filter_repository_files(
        tree_data["tree"]
    )

    repository_chunks = []

    for file in filtered_files:
        content = await get_repository_file_content(
            installation_id,
            owner,
            repo,
            file['path'],
            branch,
        )

        parsed_file = parse_source_file(
            file['path'],
            content,
        )

        chunks = chunk_parsed_file(parsed_file)

        for chunk in chunks:
            chunk["sha"] = file['sha']

        repository_chunks.extend(chunks)

    return repository_chunks
