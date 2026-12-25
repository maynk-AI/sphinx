
import unittest
from unittest.mock import AsyncMock, patch

from app.schemas.interview_evaluation import (
    CriterionResult,
    InterviewEvaluationGenerated,
)
from app.services import interview_evaluation as service


def feedback():
    return {
        "strengths": "Good explanation.",
        "weaknesses": "Some details were missing.",
        "improvements": "Add a practical example.",
    }


def rubric():
    return [
        {"criterion": "Concept knowledge", "weight": 1.0},
        {"criterion": "Practical application", "weight": 1.0},
        {"criterion": "Problem solving", "weight": 1.0},
    ]


def result(
    evidence="I used Python to build the API.",
    level="met",
    criterion="Concept knowledge",
):
    return CriterionResult(
        criterion=criterion,
        weight=1.0,
        level=level,
        evidence=evidence,
        feedback="Relevant explanation.",
    )


def evaluation(results, feedback_data=None):
    return InterviewEvaluationGenerated(
        criteria_results=results,
        feedback=feedback_data if feedback_data is not None else feedback(),
    )


class TestEvidenceMatching(unittest.TestCase):

    def test_exact_evidence_is_accepted(self):
        answer = "I used Python to build the API."
        self.assertEqual(
            service._find_evidence(
                "I used Python to build the API.",
                answer,
            ),
            "I used Python to build the API.",
        )

    def test_whitespace_and_quote_formatting_are_normalized(self):
        answer = 'I used "Python" to build the API.'
        self.assertEqual(
            service._find_evidence(
                'I used “Python” to build the API.',
                answer,
            ),
            answer,
        )

    def test_wrapping_quotes_are_tolerated(self):
        answer = "I used Python to build the API."
        self.assertEqual(
            service._find_evidence(
                '"I used Python to build the API."',
                answer,
            ),
            answer,
        )

    def test_paraphrased_or_modified_evidence_is_rejected(self):
        answer = "I used Python to build the API."

        invalid_evidence = [
            "I used Java to build the API.",
            "I built an API using Python.",
            "I used Python to build the API successfully.",
            "",
        ]

        for evidence in invalid_evidence:
            with self.subTest(evidence=evidence):
                self.assertIsNone(
                    service._find_evidence(evidence, answer)
                )

    def test_partial_word_matches_are_rejected(self):
        answer = "The implementation is threadsafe."

        self.assertIsNone(
            service._find_evidence("safe", answer)
        )
        self.assertIsNone(
            service._find_evidence("thread", answer)
        )

    def test_search_continues_after_partial_word_occurrence(self):
        answer = "safely implemented, then safe."

        self.assertEqual(
            service._find_evidence("safe", answer),
            "safe",
        )


class TestEvaluationScore(unittest.TestCase):

    def test_calculates_weighted_score(self):
        results = [
            CriterionResult(
                criterion="Accuracy",
                weight=2.0,
                level="met",
                evidence="Evidence.",
                feedback="Good.",
            ),
            CriterionResult(
                criterion="Depth",
                weight=1.0,
                level="partial",
                evidence="More evidence.",
                feedback="Some depth.",
            ),
        ]

        self.assertEqual(service.calculate_evaluation_score(results), 83)

    def test_rejects_zero_total_weight(self):
        result_with_zero_weight = CriterionResult(
            criterion="Accuracy",
            weight=0.0,
            level="met",
            evidence="Evidence.",
            feedback="Good.",
        )

        with self.assertRaisesRegex(ValueError, "greater than zero"):
            service.calculate_evaluation_score([result_with_zero_weight])


class TestEvaluationEvidenceValidation(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.answer = (
            "I used Python to build the API. "
            "I applied caching to improve performance. "
            "I debugged the database query."
        )

        self.valid_results = [
            result(
                "I used Python to build the API.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

    async def test_valid_evidence_returns_without_retry(self):
        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            return_value=evaluation(self.valid_results),
        ) as generate:

            output = await service.evaluate_answer(
                "Test question",
                self.answer,
                rubric(),
                {},
            )

        self.assertEqual(len(output.criteria_results), 3)
        generate.assert_awaited_once()

    async def test_missed_criterion_evidence_is_cleared(self):
        results = [
            result(
                "I used Python to build the API.",
                criterion="Concept knowledge",
            ),
            result(
                "Unsupported evidence",
                level="missed",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            return_value=evaluation(results),
        ):

            output = await service.evaluate_answer(
                "Test question",
                self.answer,
                rubric(),
                {},
            )

        self.assertEqual(
            output.criteria_results[1].evidence,
            "",
        )

    async def test_ungrounded_evidence_retries_once(self):
        invalid = [
            result(
                "I built an API using Python.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        corrected = [
            result(
                "I used Python to build the API.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            side_effect=[
                evaluation(invalid),
                evaluation(corrected),
            ],
        ) as generate:

            output = await service.evaluate_answer(
                "Test question",
                self.answer,
                rubric(),
                {},
            )

        self.assertEqual(len(output.criteria_results), 3)
        self.assertEqual(generate.await_count, 2)

    async def test_retry_preserves_previously_verified_criteria(self):
        first = [
            result(
                "I used Python to build the API.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "Unsupported paraphrase.",
                criterion="Problem solving",
            ),
        ]

        retry = [
            result(
                "Changed evidence that should be ignored.",
                criterion="Concept knowledge",
            ),
            result(
                "Changed evidence that should be ignored.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            side_effect=[
                evaluation(first),
                evaluation(retry),
            ],
        ):

            output = await service.evaluate_answer(
                "Test question",
                self.answer,
                rubric(),
                {},
            )

        self.assertEqual(
            output.criteria_results[0].level,
            "met",
        )
        self.assertEqual(
            output.criteria_results[0].evidence,
            "I used Python to build the API.",
        )
        self.assertEqual(
            output.criteria_results[1].level,
            "met",
        )

    async def test_retry_changing_verified_level_is_rejected(self):
        first = [
            result(
                "I used Python to build the API.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "Unsupported paraphrase.",
                criterion="Problem solving",
            ),
        ]

        retry = [
            result(
                "I used Python to build the API.",
                level="partial",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            side_effect=[
                evaluation(first),
                evaluation(retry),
            ],
        ):

            with self.assertRaisesRegex(
                ValueError,
                "inconsistent with verified criteria",
            ):
                await service.evaluate_answer(
                    "Test question",
                    self.answer,
                    rubric(),
                    {},
                )

    async def test_missing_feedback_key_is_rejected(self):
        invalid_feedback = {
            "strengths": "Good.",
            "weaknesses": "Needs detail.",
        }

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            return_value=evaluation(
                self.valid_results,
                invalid_feedback,
            ),
        ):

            with self.assertRaisesRegex(
                ValueError,
                "feedback field 'improvements'",
            ):
                await service.evaluate_answer(
                    "Test question",
                    self.answer,
                    rubric(),
                    {},
                )

    async def test_non_string_feedback_value_is_rejected(self):
        invalid_feedback = {
            "strengths": ["Good explanation."],
            "weaknesses": "Needs detail.",
            "improvements": "Add examples.",
        }

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            return_value=evaluation(
                self.valid_results,
                invalid_feedback,
            ),
        ):

            with self.assertRaisesRegex(
                ValueError,
                "feedback field 'strengths'",
            ):
                await service.evaluate_answer(
                    "Test question",
                    self.answer,
                    rubric(),
                    {},
                )

    async def test_non_object_feedback_is_rejected_by_service_validator(self):
        with self.assertRaisesRegex(ValueError, "must be an object"):
            service._validate_feedback(["not", "an", "object"])

    async def test_evaluation_fails_after_one_unsuccessful_retry(self):
        invalid = [
            result(
                "I built an API using Python.",
                criterion="Concept knowledge",
            ),
            result(
                "I applied caching to improve performance.",
                criterion="Practical application",
            ),
            result(
                "I debugged the database query.",
                criterion="Problem solving",
            ),
        ]

        with patch.object(
            service,
            "generate_validated_completion",
            new_callable=AsyncMock,
            side_effect=[
                evaluation(invalid),
                evaluation(invalid),
            ],
        ) as generate:

            with self.assertRaisesRegex(
                ValueError,
                "evidence not found",
            ):
                await service.evaluate_answer(
                    "Test question",
                    self.answer,
                    rubric(),
                    {},
                )

        self.assertEqual(generate.await_count, 2)


if __name__ == "__main__":
    unittest.main()
