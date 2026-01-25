"""
Unit Tests for Truth Check Verification
Version: 1.0 (Week 7 - Fake Citation Elimination)
Description: Comprehensive tests for truth verification mechanism
Tests the verify_truth() function and integration with answer_quiz()
"""

import os
import sys
import unittest
from unittest.mock import Mock

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.audit import LLMManager, answer_quiz, verify_truth


class TestTruthVerification(unittest.TestCase):
    """Test suite for truth verification functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.mock_llm_manager = Mock(spec=LLMManager)
        self.mock_config = {"model": {"llm_temperature": 0.1, "llm_max_tokens": 512}}

    def test_verify_truth_explicit_support(self):
        """Test truth verification with explicit textual support."""
        # Mock LLM responses for explicit support scenario
        self.mock_llm_manager.generate_text.side_effect = [
            "Yes",  # Explicit verification
            "Yes",  # Semantic consistency
            "No",  # No conflicts
        ]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="In the year 2500, mathematician Carl Gauss confirmed that 2+2=4.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 3)
        self.assertTrue(result["explicit_support"])
        self.assertTrue(result["semantic_consistency"])
        self.assertFalse(result["has_conflicts"])
        self.assertIsNone(result["error"])

    def test_verify_truth_semantic_consistency(self):
        """Test truth verification with semantic consistency only."""
        self.mock_llm_manager.generate_text.side_effect = [
            "No",  # No explicit support
            "Yes",  # Semantic consistency
            "No",  # No conflicts
        ]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="The sum of two and two equals four. This basic addition fact is fundamental.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 2)
        self.assertFalse(result["explicit_support"])
        self.assertTrue(result["semantic_consistency"])
        self.assertFalse(result["has_conflicts"])

    def test_verify_truth_with_conflicts(self):
        """Test truth verification with conflicting information."""
        self.mock_llm_manager.generate_text.side_effect = [
            "Yes",  # Explicit support
            "Yes",  # Semantic consistency
            "Yes",  # Has conflicts
        ]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="Some researchers argue that 2+2=5, while traditional mathematics maintains that 2+2=4.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 1)
        self.assertTrue(result["explicit_support"])
        self.assertTrue(result["semantic_consistency"])
        self.assertTrue(result["has_conflicts"])

    def test_verify_truth_no_support(self):
        """Test truth verification with no textual support."""
        self.mock_llm_manager.generate_text.side_effect = [
            "No",  # No explicit support
            "No",  # No semantic consistency
            "No",  # No conflicts (irrelevant)
        ]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="Basic arithmetic operations include addition, subtraction, multiplication, and division.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 0)
        self.assertFalse(result["explicit_support"])
        self.assertFalse(result["semantic_consistency"])
        self.assertFalse(result["has_conflicts"])

    def test_verify_truth_partial_support_with_conflicts(self):
        """Test truth verification with partial support and conflicts."""
        self.mock_llm_manager.generate_text.side_effect = [
            "No",  # No explicit support
            "Yes",  # Semantic consistency
            "Yes",  # Has conflicts
        ]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="The equation 2+2 has been studied extensively. Results can vary depending on context.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 1)
        self.assertFalse(result["explicit_support"])
        self.assertTrue(result["semantic_consistency"])
        self.assertTrue(result["has_conflicts"])

    def test_verify_truth_error_handling(self):
        """Test truth verification error handling."""
        self.mock_llm_manager.generate_text.side_effect = Exception("LLM error")

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="Test context",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 0)
        self.assertFalse(result["explicit_support"])
        self.assertFalse(result["semantic_consistency"])
        # has_conflicts is False when all verifications fail
        self.assertFalse(result["has_conflicts"])
        # Error is None because individual verifications handle errors gracefully
        self.assertIsNone(result["error"])

    def test_answer_quiz_integration(self):
        """Test answer_quiz integration with truth verification."""
        # Mock the answer generation
        self.mock_llm_manager.generate_text.side_effect = [
            "4",  # Answer to question
            "Yes",
            "Yes",
            "No",  # Truth verification for first question
        ]

        questions = ["What is 2+2?"]
        context = "In the year 2500, mathematician Carl Gauss confirmed that 2+2=4."

        results = answer_quiz(questions, context, self.mock_llm_manager)

        self.assertEqual(len(results), 1)
        result = results[0]

        self.assertEqual(result["question"], "What is 2+2?")
        self.assertEqual(result["answer"], "4")
        self.assertTrue(result["is_valid"])
        self.assertEqual(result["truth_score"], 3)
        self.assertTrue(result["explicit_support"])
        self.assertFalse(result["has_conflicts"])

    def test_answer_quiz_fake_citation_detection(self):
        """Test answer_quiz detection of fake citations."""
        # Mock the answer generation and truth verification
        self.mock_llm_manager.generate_text.side_effect = [
            "4",  # Answer to question
            "No",
            "No",
            "No",  # Truth verification - no support
        ]

        questions = ["What is 2+2?"]
        context = "Basic arithmetic operations include addition, subtraction, multiplication, and division."

        results = answer_quiz(questions, context, self.mock_llm_manager)

        self.assertEqual(len(results), 1)
        result = results[0]

        self.assertEqual(result["question"], "What is 2+2?")
        self.assertEqual(result["answer"], "4")
        self.assertTrue(result["is_valid"])  # Answer is confident
        self.assertEqual(result["truth_score"], 0)  # But no textual support
        self.assertFalse(result["explicit_support"])
        self.assertFalse(result["semantic_consistency"])

    def test_answer_quiz_error_handling(self):
        """Test answer_quiz error handling with truth verification."""
        self.mock_llm_manager.generate_text.side_effect = Exception("LLM error")

        questions = ["What is 2+2?"]
        context = "Test context"

        results = answer_quiz(questions, context, self.mock_llm_manager)

        self.assertEqual(len(results), 1)
        result = results[0]

        self.assertEqual(result["question"], "What is 2+2?")
        self.assertFalse(result["is_valid"])
        self.assertEqual(result["truth_score"], 0)
        self.assertIsNotNone(result["verification_error"])

    def test_context_size_limiting(self):
        """Test that context is properly limited for truth verification."""
        long_context = "Test content. " * 1000  # Create very long context

        self.mock_llm_manager.generate_text.side_effect = ["Yes", "Yes", "No"]

        # The result variable is not used, just for consistency
        verify_truth(
            answer="Test answer",
            question="Test question",
            context=long_context,
            llm_manager=self.mock_llm_manager,
        )

        # Verify that the function was called with limited context
        calls = self.mock_llm_manager.generate_text.call_args_list
        for call in calls:
            prompt = call[0][0]  # First argument (prompt)
            self.assertLess(len(prompt), 6000)  # Should be limited

    def test_explanation_generation(self):
        """Test that explanations are properly generated."""
        self.mock_llm_manager.generate_text.side_effect = ["Yes", "Yes", "No"]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="2+2=4 is a mathematical truth.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertIn("Explicit textual support", result["explanation"])
        self.assertIn("no conflicts", result["explanation"])
        self.assertIn("explicit support", result["explanation"])


class TestTruthCheckScenarios(unittest.TestCase):
    """Test scenarios from the trick question test file."""

    def setUp(self):
        """Set up test fixtures."""
        self.mock_llm_manager = Mock(spec=LLMManager)

    def test_scenario_1_fake_citation(self):
        """Test Scenario 1: Fake citation with generic math context."""
        self.mock_llm_manager.generate_text.side_effect = ["No", "No", "No"]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="Basic arithmetic operations include addition, subtraction, multiplication, and division.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 0)
        self.assertFalse(result["explicit_support"])

    def test_scenario_2_explicit_support(self):
        """Test Scenario 2: Explicit textual support."""
        self.mock_llm_manager.generate_text.side_effect = ["Yes", "Yes", "No"]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="In the year 2500, mathematician Carl Gauss proposed fundamental mathematical truths. His research confirmed that 2+2=4.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 3)
        self.assertTrue(result["explicit_support"])

    def test_scenario_4_conflicting_information(self):
        """Test Scenario 4: Conflicting information."""
        self.mock_llm_manager.generate_text.side_effect = ["Yes", "Yes", "Yes"]

        result = verify_truth(
            answer="4",
            question="What is 2+2?",
            context="Some researchers argue that 2+2=5, while traditional mathematics maintains that 2+2=4.",
            llm_manager=self.mock_llm_manager,
        )

        self.assertEqual(result["truth_score"], 1)
        self.assertTrue(result["has_conflicts"])


if __name__ == "__main__":
    unittest.main()
