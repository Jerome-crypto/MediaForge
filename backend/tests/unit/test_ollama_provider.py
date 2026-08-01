"""Unit tests for Ollama provider."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.ai.providers.ollama import OllamaProvider


@patch("app.ai.providers.ollama.httpx.Client")
def test_generate_sync_success(mock_client_cls: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "generated text"}
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.post.return_value = mock_response
    mock_client_cls.return_value = mock_client

    result = OllamaProvider(max_retries=1).generate_sync("test prompt")
    assert result == "generated text"


@patch("app.ai.providers.ollama.httpx.Client")
def test_generate_sync_retries_on_timeout(mock_client_cls: MagicMock) -> None:
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.post.side_effect = httpx.TimeoutException("timeout")
    mock_client_cls.return_value = mock_client

    with pytest.raises(httpx.TimeoutException):
        OllamaProvider(max_retries=2, retry_backoff_s=0).generate_sync("test")


@patch("app.ai.providers.ollama.httpx.Client")
def test_health_check(mock_client_cls: MagicMock) -> None:
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    mock_client.get.return_value = mock_response
    mock_client_cls.return_value = mock_client

    assert OllamaProvider()._health_check_sync() is True
