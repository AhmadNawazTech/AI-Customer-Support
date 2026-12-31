"""HTTP client for the TechStore Production RAG API."""

import logging
import os

import httpx
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

logger = logging.getLogger(__name__)

DEFAULT_API_URL = "http://127.0.0.1:8000"
REQUEST_TIMEOUT = httpx.Timeout(
    90.0,
    connect=10.0,
)


class RAGClientError(Exception):
    """Raised when the RAG service cannot return a valid response."""


def ask_rag(question: str) -> dict:
    """Submit a customer question to the authenticated RAG API."""

    if not isinstance(question, str):
        raise RAGClientError("Customer question must be text.")

    question = question.strip()

    if not question:
        raise RAGClientError("Customer question cannot be empty.")

    if len(question) > 2000:
        raise RAGClientError(
            "Customer question exceeds the maximum length."
        )

    api_url = os.getenv(
        "RAG_API_URL",
        DEFAULT_API_URL,
    ).strip().rstrip("/")

    api_key = os.getenv("RAG_API_KEY", "").strip()

    if not api_url:
        raise RAGClientError("RAG_API_URL is not configured.")

    if not api_key:
        raise RAGClientError(
            "RAG_API_KEY is not configured for the customer support application."
        )

    endpoint = f"{api_url}/api/v1/chat"

    headers = {
        "X-API-Key": api_key,
        "Content-Type": "application/json",
    }

    try:
        response = httpx.post(
            endpoint,
            headers=headers,
            json={"question": question},
            timeout=REQUEST_TIMEOUT,
        )

        response.raise_for_status()

    except httpx.TimeoutException as exc:
        logger.warning("RAG API request timed out.")
        raise RAGClientError(
            "The AI support service took too long to respond. Please try again."
        ) from exc

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code

        logger.warning(
            "RAG API returned HTTP status %s.",
            status_code,
        )

        messages = {
            401: "AI support authentication failed. Please contact support.",
            422: "Your question could not be processed. Please rephrase it.",
            429: "AI support is receiving too many requests. Please wait and try again.",
            500: "AI support encountered an internal error. Please try again.",
            503: "AI support is temporarily unavailable. Please try again.",
        }

        message = messages.get(
            status_code,
            "AI support is temporarily unavailable. Please try again.",
        )

        raise RAGClientError(message) from exc

    except httpx.RequestError as exc:
        logger.warning(
            "Could not connect to the RAG API: %s",
            type(exc).__name__,
        )

        raise RAGClientError(
            "Could not connect to AI support. Please try again later."
        ) from exc

    try:
        payload = response.json()

    except ValueError as exc:
        logger.error("RAG API returned invalid JSON.")
        raise RAGClientError(
            "AI support returned an invalid response."
        ) from exc

    if not isinstance(payload, dict):
        raise RAGClientError(
            "AI support returned an unexpected response."
        )

    status = payload.get("status")

    if status not in {"success", "blocked", "no_evidence"}:
        logger.error("RAG API returned an unknown response status.")
        raise RAGClientError(
            "AI support returned an unexpected response status."
        )

    answer = payload.get("answer")

    if status == "success" and (
        not isinstance(answer, str) or not answer.strip()
    ):
        raise RAGClientError(
            "AI support did not return a valid answer."
        )

    logger.info(
        "RAG request completed. Status: %s; cache: %s",
        status,
        payload.get("cache_status", "unknown"),
    )

    return {
        "status": status,
        "message": payload.get("message", ""),
        "answer": answer,
        "sources": payload.get("sources", []),
        "cache_status": payload.get("cache_status", "unknown"),
        "faithfulness": payload.get("faithfulness"),
        "security_findings": payload.get("security_findings", []),
    }
