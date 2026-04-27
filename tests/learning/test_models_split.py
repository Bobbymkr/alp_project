from src.learning.models import (
    ApprovedSource,
    Base,
    BenchmarkQuestion,
    DeletionLog,
    DiscoveredResource,
    EvaluationSession,
    Goal,
    GoalDecomposition,
    LearnedResource,
    ProcessingJob,
    ResourceGoalMapping,
)


def test_models_facade_exposes_expected_tables() -> None:
    expected_tables = {
        "approved_sources",
        "benchmark_questions",
        "deletion_log",
        "discovered_resources",
        "evaluation_sessions",
        "goal_decompositions",
        "goals",
        "learned_resources",
        "processing_jobs",
        "resource_goal_mapping",
    }
    assert expected_tables.issubset(Base.metadata.tables)


def test_models_facade_exposes_split_classes() -> None:
    for model in (
        Goal,
        GoalDecomposition,
        ApprovedSource,
        DiscoveredResource,
        ResourceGoalMapping,
        ProcessingJob,
        LearnedResource,
        EvaluationSession,
        BenchmarkQuestion,
        DeletionLog,
    ):
        assert hasattr(model, "__tablename__")
