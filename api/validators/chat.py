"""
Chat Validators
Input validation for chat-related endpoints.
"""

from typing import List

from api.validators.common import (
    ValidationError,
    detect_xss,
    validate_length,
    validate_no_control_chars,
    validate_float_range,
    validate_list_length,
)


class ChatValidator:
    """Validator for chat request payloads."""

    QUERY_MIN_LENGTH = 3
    QUERY_MAX_LENGTH = 10000

    BATCH_MIN_QUERIES = 1
    BATCH_MAX_QUERIES = 10

    MAX_CHUNKS_MIN = 1
    MAX_CHUNKS_MAX = 10

    TEMPERATURE_MIN = 0.0
    TEMPERATURE_MAX = 2.0

    @classmethod
    def validate_query(cls, query: str) -> str:
        """
        Validate a single chat query.

        Args:
            query: User query string

        Returns:
            Validated and sanitized query

        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(query, str):
            raise ValidationError("Query must be a string", "query")

        query = query.strip()

        validate_length(
            query,
            min_length=cls.QUERY_MIN_LENGTH,
            max_length=cls.QUERY_MAX_LENGTH,
            field="query",
        )

        validate_no_control_chars(query, "query")

        is_safe, pattern = detect_xss(query)
        if not is_safe:
            raise ValidationError(
                f"Query contains potentially dangerous content: {pattern}", "query"
            )

        return query

    @classmethod
    def validate_batch_queries(cls, queries: List[str]) -> List[str]:
        """
        Validate a batch of queries.

        Args:
            queries: List of query strings

        Returns:
            Validated list of queries

        Raises:
            ValidationError: If validation fails
        """
        validate_list_length(
            queries,
            min_length=cls.BATCH_MIN_QUERIES,
            max_length=cls.BATCH_MAX_QUERIES,
            field="queries",
        )

        validated = []
        for i, query in enumerate(queries):
            try:
                validated.append(cls.validate_query(query))
            except ValidationError as e:
                raise ValidationError(
                    f"Query {i + 1}: {e.message}", f"queries[{i}]"
                ) from e

        return validated

    @classmethod
    def validate_max_chunks(cls, max_chunks: int) -> int:
        """
        Validate max_chunks parameter.

        Args:
            max_chunks: Maximum chunks to retrieve

        Returns:
            Validated max_chunks

        Raises:
            ValidationError: If validation fails
        """
        from api.validators.common import validate_integer_range

        return validate_integer_range(
            max_chunks,
            min_val=cls.MAX_CHUNKS_MIN,
            max_val=cls.MAX_CHUNKS_MAX,
            field="max_chunks",
        )

    @classmethod
    def validate_temperature(cls, temperature: float) -> float:
        """
        Validate temperature parameter.

        Args:
            temperature: LLM temperature setting

        Returns:
            Validated temperature

        Raises:
            ValidationError: If validation fails
        """
        return validate_float_range(
            temperature,
            min_val=cls.TEMPERATURE_MIN,
            max_val=cls.TEMPERATURE_MAX,
            field="temperature",
        )

    @classmethod
    def validate_chat_request(cls, query: str) -> str:
        """
        Validate complete chat request.

        Args:
            query: User query string

        Returns:
            Validated query
        """
        return cls.validate_query(query)

    @classmethod
    def validate_batch_request(
        cls, queries: List[str], max_chunks: int, temperature: float
    ) -> tuple:
        """
        Validate complete batch chat request.

        Args:
            queries: List of query strings
            max_chunks: Maximum chunks to retrieve
            temperature: LLM temperature setting

        Returns:
            Tuple of (validated_queries, validated_max_chunks, validated_temperature)
        """
        validated_queries = cls.validate_batch_queries(queries)
        validated_max_chunks = cls.validate_max_chunks(max_chunks)
        validated_temperature = cls.validate_temperature(temperature)

        return (validated_queries, validated_max_chunks, validated_temperature)
