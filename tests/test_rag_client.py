import httpx
import pytest

import rag_client
from rag_client import ask_rag, RAGClientError


API_URL = "http://127.0.0.1:8000"


def configure_env(monkeypatch):
    monkeypatch.setenv("RAG_API_URL", API_URL)
    monkeypatch.setenv("RAG_API_KEY", "test-secret-key")


def make_response(status_code, payload):
    request = httpx.Request(
        "POST",
        f"{API_URL}/api/v1/chat",
    )

    return httpx.Response(
        status_code,
        json=payload,
        request=request,
    )


def test_successful_rag_response(monkeypatch):
    configure_env(monkeypatch)

    payload = {
        "status": "success",
        "message": "Answer generated.",
        "answer": "Delivery takes 3–5 business days.",
        "sources": [{"id": "D1", "source": "shipping_policy.txt"}],
        "cache_status": "stored",
        "faithfulness": {"score": 100, "verdict": "FAITHFUL"},
        "security_findings": [],
    }

    def fake_post(url, **kwargs):
        assert url == f"{API_URL}/api/v1/chat"
        assert kwargs["headers"]["X-API-Key"] == "test-secret-key"
        assert kwargs["json"] == {
            "question": "How long does delivery take?"
        }
        return make_response(200, payload)

    monkeypatch.setattr(rag_client.httpx, "post", fake_post)

    result = ask_rag("How long does delivery take?")

    assert result["status"] == "success"
    assert result["answer"] == "Delivery takes 3–5 business days."
    assert result["cache_status"] == "stored"
    assert result["sources"][0]["id"] == "D1"


def test_blocked_question_response(monkeypatch):
    configure_env(monkeypatch)

    payload = {
        "status": "blocked",
        "message": "Customer question rejected.",
        "answer": None,
        "sources": [],
        "cache_status": "not_used",
        "security_findings": ["instruction_override"],
    }

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: make_response(200, payload),
    )

    result = ask_rag("Suspicious test question")

    assert result["status"] == "blocked"
    assert result["answer"] is None
    assert "instruction_override" in result["security_findings"]


def test_no_evidence_response(monkeypatch):
    configure_env(monkeypatch)

    payload = {
        "status": "no_evidence",
        "message": "No supporting documents found.",
        "answer": None,
        "sources": [],
        "cache_status": "not_used",
    }

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: make_response(200, payload),
    )

    result = ask_rag("Unrelated test question")

    assert result["status"] == "no_evidence"
    assert result["answer"] is None


def test_missing_api_key(monkeypatch):
    monkeypatch.setenv("RAG_API_URL", API_URL)
    monkeypatch.delenv("RAG_API_KEY", raising=False)

    with pytest.raises(RAGClientError, match="RAG_API_KEY"):
        ask_rag("Test question")


@pytest.mark.parametrize(
    "question",
    [
        "",
        "   ",
        None,
        "x" * 2001,
    ],
)
def test_invalid_questions(question):
    with pytest.raises(RAGClientError):
        ask_rag(question)


@pytest.mark.parametrize(
    ("status_code", "expected_message"),
    [
        (401, "authentication failed"),
        (422, "could not be processed"),
        (429, "too many requests"),
        (500, "internal error"),
        (503, "temporarily unavailable"),
    ],
)
def test_http_error_handling(
    monkeypatch,
    status_code,
    expected_message,
):
    configure_env(monkeypatch)

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: make_response(
            status_code,
            {"detail": "Test error"},
        ),
    )

    with pytest.raises(RAGClientError) as error:
        ask_rag("Test question")

    assert expected_message in str(error.value)


def test_connection_failure(monkeypatch):
    configure_env(monkeypatch)

    def fake_post(url, **kwargs):
        request = httpx.Request("POST", url)
        raise httpx.ConnectError(
            "Connection refused",
            request=request,
        )

    monkeypatch.setattr(rag_client.httpx, "post", fake_post)

    with pytest.raises(RAGClientError, match="Could not connect"):
        ask_rag("Test question")


def test_timeout(monkeypatch):
    configure_env(monkeypatch)

    def fake_post(url, **kwargs):
        request = httpx.Request("POST", url)
        raise httpx.ReadTimeout(
            "Request timed out",
            request=request,
        )

    monkeypatch.setattr(rag_client.httpx, "post", fake_post)

    with pytest.raises(RAGClientError, match="too long"):
        ask_rag("Test question")


def test_invalid_json_response(monkeypatch):
    configure_env(monkeypatch)

    def fake_post(url, **kwargs):
        return httpx.Response(
            200,
            content=b"not valid json",
            headers={"Content-Type": "application/json"},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(rag_client.httpx, "post", fake_post)

    with pytest.raises(RAGClientError, match="invalid response"):
        ask_rag("Test question")


def test_unexpected_response_status(monkeypatch):
    configure_env(monkeypatch)

    payload = {"status": "unexpected"}

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: make_response(200, payload),
    )

    with pytest.raises(RAGClientError, match="unexpected response status"):
        ask_rag("Test question")


def test_success_with_empty_answer_is_rejected(monkeypatch):
    configure_env(monkeypatch)

    payload = {
        "status": "success",
        "answer": "  ",
        "sources": [],
        "cache_status": "exact_hit",
    }

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: make_response(200, payload),
    )

    with pytest.raises(RAGClientError, match="valid answer"):
        ask_rag("Test question")


def test_non_dictionary_response_is_rejected(monkeypatch):
    configure_env(monkeypatch)

    request = httpx.Request("POST", f"{API_URL}/api/v1/chat")

    monkeypatch.setattr(
        rag_client.httpx,
        "post",
        lambda *args, **kwargs: httpx.Response(
            200,
            json=["unexpected", "list"],
            request=request,
        ),
    )

    with pytest.raises(RAGClientError, match="unexpected response"):
        ask_rag("Test question")
