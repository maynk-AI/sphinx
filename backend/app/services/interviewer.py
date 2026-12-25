
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.schemas.interview import (
    Difficulty,
    InterviewQuestions,
    QuestionCategory,
)
from app.services.ai_client import generate_validated_completion
from app.services.chunk_retrieval import get_repository_chunks
from app.services.prompt_builder import build_followup_prompt, build_question_prompt
from app.services.relevant_chunk_selector import select_relevant_chunks
from app.services.chunk_retrieval import RepositoryChunk
from app.models.repository import Repository



def format_repository_context(chunks: list[RepositoryChunk]) -> str:
    return "\n\n".join(
        f"File: {chunk['file_path']}\n"
        + f"Code:\n{chunk['content']}"
        for chunk in chunks
)

async def generate_interview_question(
    difficulty: Difficulty,
    category: QuestionCategory,
    db: Session,
    repository_id: UUID,
) -> InterviewQuestions:

    repository = db.execute(
        select(Repository)
        .where(Repository.id == repository_id)
        .with_for_update(read=True)
    ).scalar_one_or_none()

    if repository is None or repository.sync_status != "completed":
        raise ValueError("Repository indexing is not complete")

    chunks = get_repository_chunks(db, repository_id)

    if not chunks:
        raise ValueError("No chunks found for this repository")

    chunks = select_relevant_chunks(
        chunks=chunks,
        category=category,
    )

    repository_context = format_repository_context(chunks)

    if not repository_context.strip():
        raise ValueError("Repository context is empty")

    allowed_files = sorted({chunk["file_path"] for chunk in chunks})
    available_files = set(allowed_files)

    messages = build_question_prompt(
        repository_context=repository_context,
        difficulty=difficulty,
        category=category,
        allowed_file_paths=allowed_files,
    )

    db.commit()

    question = await generate_validated_completion(
        messages,
        InterviewQuestions,
    )

    unknown_related = set(question.related_files) - available_files
    unknown_evidence = set(question.code_evidence) - available_files

    if unknown_related or unknown_evidence:
        messages.append({
            "role": "user",
            "content": (
                "Your previous response contained invalid file references.\n"
                f"Invalid related_files: {sorted(unknown_related)}\n"
                f"Invalid code_evidence keys: {sorted(unknown_evidence)}\n\n"
                "Regenerate the complete JSON response. Use only exact file "
                "paths from the ALLOWED FILE PATHS list in the original "
                "prompt. Do not change the requested difficulty or category. "
                "If no relevant files exist, use an empty related_files list "
                "and an empty code_evidence object."
            ),
        })

        question = await generate_validated_completion(
            messages,
            InterviewQuestions,
        )

        unknown_related = set(question.related_files) - available_files
        unknown_evidence = set(question.code_evidence) - available_files

        if unknown_related:
            raise ValueError("AI returned unknown related files after retry")

        if unknown_evidence:
            raise ValueError("AI returned unknown evidence files after retry")

    if not question.question.strip():
        raise ValueError("AI generated an empty question")

    if question.difficulty != difficulty:
        raise ValueError("AI returned an incorrect difficulty")

    if question.category != category:
        raise ValueError("AI returned an incorrect category")

    if not 3 <= len(question.rubric) <= 5:
        raise ValueError("AI returned an invalid rubric")

    criterion_names = [item.criterion for item in question.rubric]

    if len(set(criterion_names)) != len(criterion_names):
        raise ValueError("AI returned duplicate rubric criteria")

    if round(sum(item.weight for item in question.rubric), 2) != 10:
        raise ValueError("Rubric weights must total 10")

    if any(not evidence.strip() for evidence in question.code_evidence.values()):
        raise ValueError("AI returned empty code evidence")

    return question


async def generate_followup_question(
    original_question:str,
    candidate_answer:str,
    evaluation_feedback:dict[str, object],
    difficulty:Difficulty,
    category:QuestionCategory,
    db:Session,
    repository_id:UUID
) -> InterviewQuestions:

    repository = db.execute(
        select(Repository)
        .where(Repository.id == repository_id)
        .with_for_update(read=True)
    ).scalar_one_or_none()
    if repository is None or repository.sync_status != "completed":
        raise ValueError("Repository indexing is not complete")

    chunks = get_repository_chunks(db,repository_id)

    if not chunks :
        raise ValueError("No chunks found for this repository")

    chunks = select_relevant_chunks(chunks=chunks,category=category)

    repository_context = format_repository_context(chunks)

    if not repository_context.strip():
        raise ValueError("Repository context is empty")

    messages = build_followup_prompt(
        original_question=original_question,
        candidate_answer=candidate_answer,
        evaluation_feedback=evaluation_feedback,
        difficulty=difficulty,
        category=category,
        repository_context=repository_context,
    )

    db.commit()
    question = await generate_validated_completion(messages, InterviewQuestions)

    if not question.question.strip():
        raise ValueError("AI generated an empty follow-up question")

    if question.question.strip() == original_question.strip():
        raise ValueError("AI repeated the original question")

    if question.difficulty != difficulty or question.category != category:
        raise ValueError("AI returned incorrect difficulty or category")

    if not 3 <= len(question.rubric) <= 5:
        raise ValueError("AI returned an invalid rubric")

    criterion_names = [item.criterion for item in question.rubric]
    if len(set(criterion_names)) != len(criterion_names):
        raise ValueError("AI returned duplicate rubric criteria")

    if round(sum(item.weight for item in question.rubric), 2) != 10:
        raise ValueError("Rubric weights must total 10")

    available_files = {chunk["file_path"] for chunk in chunks}

    if not set(question.related_files).issubset(available_files):
        raise ValueError("AI returned unknown related files")

    if not set(question.code_evidence).issubset(available_files):
        raise ValueError("AI returned unknown evidence files")

    if any(not evidence.strip() for evidence in question.code_evidence.values()):
        raise ValueError("AI returned empty code evidence")

    return question
