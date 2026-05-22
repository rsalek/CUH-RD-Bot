"""Small retrieval helpers for the CUH R&D Streamlit assistant."""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


STOP_WORDS = {
    "a",
    "about",
    "after",
    "all",
    "also",
    "am",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "before",
    "by",
    "can",
    "for",
    "from",
    "has",
    "have",
    "how",
    "i",
    "in",
    "is",
    "it",
    "its",
    "me",
    "my",
    "need",
    "of",
    "on",
    "or",
    "our",
    "please",
    "project",
    "research",
    "should",
    "study",
    "that",
    "the",
    "their",
    "this",
    "to",
    "up",
    "what",
    "when",
    "with",
    "you",
    "your",
}


@dataclass(frozen=True)
class ResourceLink:
    label: str
    url: str


@dataclass(frozen=True)
class SourceDocument:
    title: str
    url: str
    section: str
    text: str
    tags: tuple[str, ...]
    links: tuple[ResourceLink, ...] = ()


@dataclass(frozen=True)
class SearchResult:
    document: SourceDocument
    score: float
    matched_terms: tuple[str, ...]


def tokenize(text: str) -> list[str]:
    """Return simple normalized tokens for lightweight local retrieval."""
    normalized = text.lower().replace("r&d", "rd").replace("r and d", "rd")
    tokens = re.findall(r"[a-z0-9']+", normalized)
    return [
        canonicalize_token(token)
        for token in tokens
        if (len(token) > 2 or token == "rd") and token not in STOP_WORDS
    ]


def canonicalize_token(token: str) -> str:
    if token.endswith("ied") and len(token) > 5:
        return token[:-3] + "y"
    if token.endswith("ed") and len(token) > 5:
        return token[:-2]
    if token.endswith("ing") and len(token) > 6:
        return token[:-3]
    return token


def load_source_documents(path: str | Path) -> list[SourceDocument]:
    with Path(path).open("r", encoding="utf-8") as handle:
        raw_documents = json.load(handle)

    documents: list[SourceDocument] = []
    for item in raw_documents:
        links = tuple(
            ResourceLink(label=link["label"], url=link["url"])
            for link in item.get("links", [])
            if link.get("label") and link.get("url")
        )
        documents.append(
            SourceDocument(
                title=item["title"],
                url=item.get("url", ""),
                section=item.get("section", item["title"]),
                text=item["text"].strip(),
                tags=tuple(item.get("tags", [])),
                links=links,
            )
        )
    return documents


def make_uploaded_document(filename: str, text: str) -> SourceDocument:
    return SourceDocument(
        title=filename,
        url="Uploaded document",
        section="Uploaded SOP",
        text=collapse_whitespace(text),
        tags=("uploaded", "sop"),
        links=(),
    )


def collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _document_terms(document: SourceDocument) -> list[str]:
    weighted_text = " ".join(
        [
            document.title,
            document.section,
            " ".join(document.tags),
            document.text,
            " ".join(f"{link.label} {link.url}" for link in document.links),
        ]
    )
    return tokenize(weighted_text)


def search_documents(
    query: str,
    documents: Sequence[SourceDocument],
    *,
    limit: int = 4,
) -> list[SearchResult]:
    query_terms = tokenize(query)
    if not query_terms:
        return []

    doc_terms = [_document_terms(document) for document in documents]
    document_frequency = {
        term: sum(1 for terms in doc_terms if term in terms) for term in set(query_terms)
    }
    total_documents = max(len(documents), 1)

    scored: list[SearchResult] = []
    for document, terms in zip(documents, doc_terms):
        term_counts = {term: terms.count(term) for term in set(terms)}
        matched_terms = sorted(set(query_terms).intersection(term_counts))
        if not matched_terms:
            continue

        score = 0.0
        for term in matched_terms:
            idf = math.log((1 + total_documents) / (1 + document_frequency[term])) + 1
            score += (1 + math.log(term_counts[term])) * idf

        tag_boost = sum(1 for tag in document.tags if tag.lower() in query.lower())
        section_boost = 1.2 if any(term in tokenize(document.section) for term in query_terms) else 0
        scored.append(
            SearchResult(
                document=document,
                score=score + tag_boost + section_boost,
                matched_terms=tuple(matched_terms),
            )
        )

    return sorted(scored, key=lambda result: result.score, reverse=True)[:limit]


def build_answer(
    query: str,
    results: Sequence[SearchResult],
    *,
    answer_length: str = "Standard",
) -> str:
    if not results:
        return (
            "I could not find a confident match in the CUH R&D source pack. "
            "For live study-specific advice, contact CUH R&D at CUH.research@nhs.net."
        )

    leading = results[0].document
    bullet_count = {"Brief": 2, "Standard": 3, "Detailed": 4}.get(answer_length, 3)
    bullets = [summarize_document(result.document, query) for result in results[:bullet_count]]
    answer = [
        f"Based on the CUH R&D source pack, the most relevant area is **{leading.section}**.",
        "",
    ]
    answer.extend(f"- {bullet}" for bullet in bullets)
    answer.extend(
        [
            "",
            "This is a navigation aid, not a substitute for an R&D decision. "
            "For confirmation or study-specific interpretation, email CUH.research@nhs.net.",
        ]
    )
    return "\n".join(answer)


def summarize_document(document: SourceDocument, query: str) -> str:
    sentences = split_sentences(document.text)
    query_terms = set(tokenize(query))
    if not sentences:
        return document.text[:240]

    ranked = sorted(
        sentences,
        key=lambda sentence: len(query_terms.intersection(tokenize(sentence))),
        reverse=True,
    )
    selected = ranked[0] if ranked else sentences[0]
    return selected if len(selected) <= 260 else selected[:257].rstrip() + "..."


def split_sentences(text: str) -> list[str]:
    compact = collapse_whitespace(text)
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", compact) if sentence.strip()]


def source_labels(results: Iterable[SearchResult]) -> list[str]:
    labels = []
    for result in results:
        document = result.document
        if document.url:
            labels.append(f"{document.section} - {document.url}")
        else:
            labels.append(document.section)
    return labels


def results_as_context(results: Sequence[SearchResult], *, max_chars: int = 7000) -> str:
    chunks = []
    used = 0
    for index, result in enumerate(results, start=1):
        document = result.document
        links = "\n".join(f"- {link.label}: {link.url}" for link in document.links[:8])
        chunk = (
            f"Source {index}: {document.section}\n"
            f"Page: {document.url or 'Uploaded document'}\n"
            f"Matched terms: {', '.join(result.matched_terms)}\n"
            f"Text: {document.text}\n"
        )
        if links:
            chunk += f"Resource links:\n{links}\n"

        if used + len(chunk) > max_chars:
            remaining = max_chars - used
            if remaining > 300:
                chunks.append(chunk[:remaining])
            break
        chunks.append(chunk)
        used += len(chunk)
    return "\n---\n".join(chunks)
