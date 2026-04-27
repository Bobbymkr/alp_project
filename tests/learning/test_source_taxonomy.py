from src.learning.model_defs.states import ResourceOriginType, SourceType
from src.perspective.models import SourceAuthority, SourceType as ContentSourceType
from src.source_taxonomy import (
    ContentSourceType as SharedContentSourceType,
    DiscoverySourceType,
    detect_content_source_type,
    get_extraction_kind_for_discovery_source,
    map_discovery_to_content_source,
)


def test_learning_source_type_aliases_shared_discovery_enum() -> None:
    assert SourceType is DiscoverySourceType
    assert ResourceOriginType is DiscoverySourceType


def test_perspective_source_type_aliases_shared_content_enum() -> None:
    assert ContentSourceType is SharedContentSourceType


def test_discovery_source_maps_to_content_and_extraction_kind() -> None:
    assert (
        map_discovery_to_content_source(DiscoverySourceType.ARXIV_CATEGORY).value
        == SharedContentSourceType.ARXIV.value
    )
    assert (
        get_extraction_kind_for_discovery_source(DiscoverySourceType.PODCAST_RSS)
        == "audio"
    )


def test_detect_content_source_type_handles_paths_and_metadata() -> None:
    assert (
        detect_content_source_type("https://arxiv.org/abs/1234.5678").value
        == SharedContentSourceType.ARXIV.value
    )
    assert (
        detect_content_source_type(
            "https://youtube.com/watch?v=1",
            {"channel_verified": True},
        ).value
        == SharedContentSourceType.YOUTUBE_VERIFIED.value
    )
    assert (
        detect_content_source_type("lecture.mp3").value
        == SharedContentSourceType.AUDIO.value
    )


def test_source_authority_uses_shared_detection_helper() -> None:
    detected = SourceAuthority.detect_source_type(
        "paper.pdf",
        {"publisher_type": "academic"},
    )
    assert detected == SharedContentSourceType.PDF_ACADEMIC.value
