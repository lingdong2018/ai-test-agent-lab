from pathlib import Path

import pytest

from ai_test_agent_lab.llm_client import LLMClient
from ai_test_agent_lab.mock_llm import MockLLMServer
from ai_test_agent_lab.petstore_mock import PetstoreServer

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


@pytest.fixture(scope="session")
def examples() -> Path:
    return EXAMPLES


@pytest.fixture()
def mock_llm():
    with MockLLMServer() as server:
        yield server


@pytest.fixture()
def llm_client(mock_llm) -> LLMClient:
    return LLMClient(base_url=mock_llm.base_url, api_key=mock_llm.api_key, model="mock-model")


@pytest.fixture()
def petstore():
    with PetstoreServer() as server:
        yield server
