"""DataForSEO AI Optimization API - AI search volume and LLM mentions (ChatGPT, Google AI)."""
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dataforseo_client.rest import ApiException
from dataforseo_client.models.ai_optimization_l_lm_mentions_domain_element import (
    AiOptimizationLLmMentionsDomainElement,
)
from dataforseo_client.models.ai_optimization_l_lm_mentions_keyword_element import (
    AiOptimizationLLmMentionsKeywordElement,
)
from dataforseo_client.models.ai_optimization_llm_mentions_search_mentions_live_request_info import (
    AiOptimizationLlmMentionsSearchMentionsLiveRequestInfo,
)
from dataforseo_client.models.ai_optimization_llm_mentions_target_metrics_live_request_info import (
    AiOptimizationLlmMentionsTargetMetricsLiveRequestInfo,
)
from dataforseo_client.models.ai_optimization_llm_mentions_top_mentioned_domains_live_request_info import (
    AiOptimizationLlmMentionsTopMentionedDomainsLiveRequestInfo,
)
from dataforseo_client.models.ai_optimization_llm_mentions_top_mentioned_pages_live_request_info import (
    AiOptimizationLlmMentionsTopMentionedPagesLiveRequestInfo,
)
from dataforseo_client.models.ai_optimization_llm_mentions_top_mentioned_brands_live_request_info import (
    AiOptimizationLlmMentionsTopMentionedBrandsLiveRequestInfo,
)
from dataforseo_client.models.ai_optimization_llm_mentions_historical_live_request_info import (
    AiOptimizationLlmMentionsHistoricalLiveRequestInfo,
)

from core.client import get_client
from core.storage import save_result
from config.settings import settings


# ============================================================================
# HELPERS
# ============================================================================

def _build_targets(
    keywords: Optional[List[str]] = None,
    domains: Optional[List[str]] = None,
    match_type: str = "word_match",
    include_subdomains: bool = True
) -> List[Any]:
    """
    Build LLM Mentions target elements (max 10 in total).

    The target field is polymorphic (domain/keyword), so typed elements are
    built explicitly instead of passing plain dicts.
    """
    targets: List[Any] = []
    for kw in keywords or []:
        targets.append(AiOptimizationLLmMentionsKeywordElement(
            keyword=kw,
            match_type=match_type
        ))
    for domain in domains or []:
        targets.append(AiOptimizationLLmMentionsDomainElement(
            domain=domain.replace("https://", "").replace("http://", "").replace("www.", "").strip("/"),
            include_subdomains=include_subdomains
        ))
    if not targets:
        raise ValueError("Specify at least one keyword or domain as target")
    return targets[:10]


def _target_label(keywords: Optional[List[str]], domains: Optional[List[str]]) -> str:
    """Primary target name used in result filenames."""
    return (keywords or domains or ["bulk"])[0]


# ============================================================================
# AI KEYWORD DATA
# ============================================================================

def get_ai_search_volume(
    keywords: List[str],
    location_name: str = None,
    language_name: str = None,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get AI search volume: how often keywords are used in AI tools (ChatGPT etc.).

    Returns current AI search volume plus monthly history for each keyword.

    Args:
        keywords: List of keywords (max 1000)
        location_name: Target location
        language_name: Target language
        save: Whether to save results

    Returns:
        Dict containing AI search volume per keyword

    Example:
        >>> result = get_ai_search_volume(["elcykel", "bästa elcykel"])
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.ai_keyword_data_keywords_search_volume_live([{
            "keywords": keywords[:1000],
            "location_name": location,
            "language_name": language
        }])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="ai_search_volume",
                keyword=keywords[0] if keywords else "bulk",
                extra_info=f"{len(keywords)}_keywords"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


# ============================================================================
# LLM MENTIONS
# ============================================================================

def get_llm_mentions(
    keywords: List[str] = None,
    domains: List[str] = None,
    platform: str = None,
    location_name: str = None,
    language_name: str = None,
    limit: int = 100,
    save: bool = True
) -> Dict[str, Any]:
    """
    Search LLM answers that mention a keyword or domain.

    Returns the individual AI answers (question, answer text, cited sources).

    Args:
        keywords: Keywords to search for in LLM answers
        domains: Domains to search for (e.g. "example.se")
        platform: "chat_gpt", "google" (AI Overview) or None for both
        location_name: Target location
        language_name: Target language
        limit: Maximum results (max 1000)
        save: Whether to save results

    Returns:
        Dict containing matching LLM mentions

    Example:
        >>> result = get_llm_mentions(keywords=["fasträntekonto"], platform="chat_gpt")
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_search_mentions_live([
            AiOptimizationLlmMentionsSearchMentionsLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform=platform,
                limit=min(limit, 1000)
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_mentions",
                keyword=_target_label(keywords, domains),
                extra_info=platform or "all_platforms"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


def get_llm_target_metrics(
    keywords: List[str] = None,
    domains: List[str] = None,
    platform: str = None,
    location_name: str = None,
    language_name: str = None,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get aggregated LLM visibility metrics for a keyword or domain.

    Returns mention counts, AI search volume and impressions, broken down
    by platform, location, language and cited source domains.

    Args:
        keywords: Keywords to measure
        domains: Domains to measure (e.g. "example.se")
        platform: "chat_gpt", "google" or None for both
        location_name: Target location
        language_name: Target language
        save: Whether to save results

    Returns:
        Dict containing aggregated mention metrics

    Example:
        >>> result = get_llm_target_metrics(domains=["sbab.se"])
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_target_metrics_live([
            AiOptimizationLlmMentionsTargetMetricsLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform=platform
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_target_metrics",
                keyword=_target_label(keywords, domains),
                extra_info=platform or "all_platforms"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


def get_llm_top_domains(
    keywords: List[str] = None,
    domains: List[str] = None,
    platform: str = None,
    location_name: str = None,
    language_name: str = None,
    limit: int = 50,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get the domains most often cited by LLMs in answers about a keyword.

    Args:
        keywords: Keywords whose LLM answers to analyze
        domains: Optional domains to use as target instead of/in addition to keywords
        platform: "chat_gpt", "google" or None for both
        location_name: Target location
        language_name: Target language
        limit: Maximum results (max 1000)
        save: Whether to save results

    Returns:
        Dict containing top cited domains with mention metrics

    Example:
        >>> result = get_llm_top_domains(keywords=["elcykel"])
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_top_mentioned_domains_live([
            AiOptimizationLlmMentionsTopMentionedDomainsLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform=platform,
                limit=min(limit, 1000)
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_top_domains",
                keyword=_target_label(keywords, domains),
                extra_info=f"limit_{limit}"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


def get_llm_top_pages(
    keywords: List[str] = None,
    domains: List[str] = None,
    platform: str = None,
    location_name: str = None,
    language_name: str = None,
    limit: int = 50,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get the pages (URLs) most often cited by LLMs in answers about a keyword.

    Args:
        keywords: Keywords whose LLM answers to analyze
        domains: Optional domains to use as target
        platform: "chat_gpt", "google" or None for both
        location_name: Target location
        language_name: Target language
        limit: Maximum results (max 1000)
        save: Whether to save results

    Returns:
        Dict containing top cited pages with mention metrics

    Example:
        >>> result = get_llm_top_pages(keywords=["fasträntekonto"])
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_top_mentioned_pages_live([
            AiOptimizationLlmMentionsTopMentionedPagesLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform=platform,
                limit=min(limit, 1000)
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_top_pages",
                keyword=_target_label(keywords, domains),
                extra_info=f"limit_{limit}"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


def get_llm_top_brands(
    keywords: List[str] = None,
    domains: List[str] = None,
    location_name: str = None,
    language_name: str = None,
    limit: int = 50,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get the brands most often mentioned by ChatGPT in answers about a keyword.

    Brand data is only available for the chat_gpt platform.

    Args:
        keywords: Keywords whose LLM answers to analyze
        domains: Optional domains to use as target
        location_name: Target location
        language_name: Target language
        limit: Maximum results (max 1000)
        save: Whether to save results

    Returns:
        Dict containing top mentioned brands

    Example:
        >>> result = get_llm_top_brands(keywords=["elcykel"])
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_top_mentioned_brands_live([
            AiOptimizationLlmMentionsTopMentionedBrandsLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform="chat_gpt",
                limit=min(limit, 1000)
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_top_brands",
                keyword=_target_label(keywords, domains),
                extra_info=f"limit_{limit}"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise


def get_llm_mentions_history(
    keywords: List[str] = None,
    domains: List[str] = None,
    platform: str = None,
    date_from: str = None,
    date_to: str = None,
    location_name: str = None,
    language_name: str = None,
    save: bool = True
) -> Dict[str, Any]:
    """
    Get historical LLM mention metrics over time for a keyword or domain.

    Args:
        keywords: Keywords to track
        domains: Domains to track (e.g. "example.se")
        platform: "chat_gpt", "google" or None for both
        date_from: Start date "yyyy-mm-dd" (earliest 2025-08-01)
        date_to: End date "yyyy-mm-dd"
        location_name: Target location
        language_name: Target language
        save: Whether to save results

    Returns:
        Dict containing mention metrics over time

    Example:
        >>> result = get_llm_mentions_history(domains=["swedbank.se"], date_from="2026-01-01")
    """
    client = get_client()
    location = location_name or settings.DEFAULT_LOCATION_NAME
    language = language_name or settings.DEFAULT_LANGUAGE_NAME

    try:
        response = client.ai_optimization.llm_mentions_historical_live([
            AiOptimizationLlmMentionsHistoricalLiveRequestInfo(
                target=_build_targets(keywords, domains),
                location_name=location,
                language_name=language,
                platform=platform,
                date_from=date_from,
                date_to=date_to
            )
        ])

        result = response.to_dict() if hasattr(response, 'to_dict') else response

        if save:
            save_result(
                result,
                category="ai_optimization",
                operation="llm_mentions_history",
                keyword=_target_label(keywords, domains),
                extra_info=platform or "all_platforms"
            )

        return result

    except ApiException as e:
        print(f"API Exception: {e}")
        raise
