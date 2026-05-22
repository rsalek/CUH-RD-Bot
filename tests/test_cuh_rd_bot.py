from pathlib import Path

from cuh_rd_bot import build_answer, load_source_documents, search_documents, tokenize
from elevenlabs_client import prepare_narration_text
from llm_clients import build_prompt


ROOT = Path(__file__).resolve().parents[1]


def test_tokenize_removes_common_words():
    assert tokenize("How do I register a new research study with CUH R&D?") == [
        "register",
        "new",
        "cuh",
        "rd",
    ]


def test_registration_question_finds_registration_source():
    documents = load_source_documents(ROOT / "data" / "cuh_rd_sources.json")
    results = search_documents("How do I register a study with CUH R&D?", documents)

    assert results
    assert results[0].document.section == "Research project registration"


def test_source_pack_loads_resource_links():
    documents = load_source_documents(ROOT / "data" / "cuh_rd_sources.json")
    parent = documents[0]

    assert len(documents) >= 30
    assert parent.links
    assert parent.links[0].label == "Setting up a research project"


def test_build_answer_uses_contact_fallback_for_no_match():
    answer = build_answer("zzzzzzzz", [])

    assert "CUH.research@nhs.net" in answer


def test_llm_prompt_contains_grounded_context():
    documents = load_source_documents(ROOT / "data" / "cuh_rd_sources.json")
    results = search_documents("Where is GCP training?", documents)
    prompt = build_prompt("Where is GCP training?", results)

    assert "Source context" in prompt
    assert "Good Clinical Practice training" in prompt
    assert "Do not invent policy" in prompt


def test_prepare_narration_text_removes_markdown_links():
    text = "Read **this** [source](https://example.org) now."

    assert prepare_narration_text(text) == "Read this source now."
