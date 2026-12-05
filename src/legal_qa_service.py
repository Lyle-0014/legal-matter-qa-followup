"""Legal matter intake and signed-document deadline follow-up."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Mapping, Sequence


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc"):
        self.base_url = base_url.rstrip("/")
        self.embedding_base_url = "https://api.infrai.cc/v1"  # base_url="https://api.infrai.cc/v1"
        self.api_key = os.environ["INFRAI_API_KEY"]

    def _post(self, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        body = json.dumps(payload).encode()
        for attempt in range(4):
            request = urllib.request.Request(
                self.base_url + path,
                data=body,
                method="POST",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            )
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except urllib.error.HTTPError as exc:
                status, raw, headers = exc.code, exc.read(), exc.headers
            except urllib.error.URLError as exc:
                raise RuntimeError(f"transport error: {exc.reason}") from exc
            envelope = json.loads(raw.decode())
            if status == 429 and attempt < 3:
                delay = headers.get("Retry-After")
                time.sleep(float(delay) if delay else 2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
            if status >= 500:
                raise RuntimeError(f"service status {status}")
            return envelope
        raise RuntimeError("request retries exhausted")

    def embedding(self, text: str) -> list[float]:
        envelope = self._post("/v1/embeddings", {"input": text, "model": "text-embedding-3-small"})
        return envelope["data"][0]["embedding"]

    def create_collection(self, collection: str, dimension: int) -> Mapping[str, Any]:
        return self._post("/v1/vector/collection/create", {"collection": collection, "dimension": dimension, "metric": "cosine", "metadata": {"domain": "legal"}})

    def upsert(self, collection: str, vectors: Sequence[Mapping[str, Any]]) -> Mapping[str, Any]:
        return self._post("/v1/vector/upsert", {"collection": collection, "vectors": list(vectors)})

    def query(self, collection: str, embedding: Sequence[float], top_k: int) -> Mapping[str, Any]:
        return self._post("/v1/vector/query", {"collection": collection, "embedding": list(embedding), "top_k": top_k, "filter": {}, "include_metadata": True})

    def rerank(self, query: str, candidates: Sequence[str], top_k: int) -> Mapping[str, Any]:
        return self._post("/v1/ai/rerank", {"query": query, "candidates": list(candidates), "top_k": top_k, "model": "auto", "vendor": "qwen"})


@dataclass(frozen=True)
class MatterIntake:
    matter_id: str
    question: str
    signed_document: str
    follow_up_days: int


def should_follow_up(days_since_delivery: int, follow_up_days: int) -> bool:
    return days_since_delivery >= follow_up_days


def answer_question(intake: MatterIntake, client: InfraiClient, collection: str = "legal-matters") -> dict[str, Any]:
    query_vector = client.embedding(intake.question)
    matches = client.query(collection, query_vector, top_k=5)
    texts = [item["metadata"]["text"] for item in matches.get("data", [])]
    ranked = client.rerank(intake.question, texts, top_k=min(3, len(texts))) if texts else {"data": []}
    return {"matter_id": intake.matter_id, "question": intake.question, "evidence": ranked.get("data", []), "follow_up_due": should_follow_up(0, intake.follow_up_days)}
