"""Hybrid subquery score option and result field at the wire boundary."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List

import httpx
import pytest

from lambdadb import LambdaDB, errors, models

KNN = {"knn": {"field": "embedding", "queryVector": [1.0, 0.0], "k": 20}}
HYBRID: Dict[str, Any] = {"rrf": [{"queryString": {"query": "body:restore"}}, KNN]}
RERANK = {"provider": "typesafe", "model": "jev-1.13.0", "queryText": "restore", "fields": ["body"]}
DOCS: List[Dict[str, Any]] = [
    {"collection": "items", "doc": {"id": "both"}, "score": 0.9, "subqueryScores": [2.39289, 0.69587]},
    {"collection": "items", "doc": {"id": "text"}, "score": 0.8, "subqueryScores": [0, None]},
    {"collection": "items", "doc": {"id": "vector"}, "score": 0.7, "subqueryScores": [None, 0.61234]},
    {"collection": "items", "doc": {"id": "neither"}, "score": 0.0, "subqueryScores": [None, None]},
]


def _query(handler, async_mode: bool, high_level: bool, **args: Any) -> models.QueryCollectionResponse:
    options: Dict[str, Any] = dict(base_url="https://api.example", project_name="project", project_api_key="test-key")

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as transport:
            client = LambdaDB(**options, async_client=transport)
            if high_level:
                return await client.collection("items").query_async(retries=None, **args)
            return await client.collections.query_async(collection_name="items", retries=None, **args)

    if async_mode:
        return asyncio.run(run())
    with httpx.Client(transport=httpx.MockTransport(handler)) as transport:
        client = LambdaDB(**options, client=transport)
        if high_level:
            return client.collection("items").query(retries=None, **args)
        return client.collections.query(collection_name="items", retries=None, **args)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("high_level", [False, True])
@pytest.mark.parametrize(("args", "expected"), [
    ({}, {}),
    ({"include_subquery_scores": None}, {}),
    ({"include_subquery_scores": False}, {"includeSubqueryScores": False}),
    ({"include_subquery_scores": True}, {"includeSubqueryScores": True}),
])
def test_option_is_sent_only_when_supplied(async_mode, high_level, args, expected) -> None:
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={
            "took": 1, "total": 1, "isDocsInline": True,
            "docs": [{"collection": "items", "doc": {"id": "1"}, "score": 0.5}]})

    response = _query(handler, async_mode, high_level, query=HYBRID, size=4, **args)
    assert bodies == [{
        "query": HYBRID, "size": 4, "consistentRead": False, "includeVectors": False, **expected}]
    assert response.results[0].subquery_scores is None
    assert "subqueryScores" not in response.results[0].model_dump(mode="json", by_alias=True)


@pytest.mark.parametrize("async_mode", [False, True])
@pytest.mark.parametrize("high_level", [False, True])
@pytest.mark.parametrize("download", [False, True])
@pytest.mark.parametrize("rerank_status", [None, "applied", "fallback"])
def test_scores_keep_nulls_and_zero(async_mode, high_level, download, rerank_status) -> None:
    docs = [{**doc, "retrievalScore": 1.5} for doc in DOCS] if rerank_status == "applied" else DOCS
    methods = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        if request.method == "GET":
            return httpx.Response(200, json=docs)
        assert json.loads(request.content)["includeSubqueryScores"] is True
        payload: Dict[str, Any] = {
            "took": 1, "total": len(docs), "docs": [] if download else docs, "isDocsInline": not download}
        if download:
            payload["docsUrl"] = "https://files.example/docs"
        if rerank_status is not None:
            payload["rerank"] = {
                "status": rerank_status, "provider": "typesafe", "model": "jev-1.13.0",
                "candidateCount": 4, "scoredCount": 4 if rerank_status == "applied" else 0, "took": 1}
        return httpx.Response(200, json=payload)

    args = {} if rerank_status is None else {"rerank": RERANK}
    response = _query(
        handler, async_mode, high_level, query=HYBRID, size=4, include_subquery_scores=True, **args)
    if download and not high_level:
        # Only the collection handle downloads results from docsUrl.
        assert methods == ["POST"] and response.results == []
        return
    assert methods == (["POST", "GET"] if download else ["POST"])
    assert [item.subquery_scores for item in response.results] == [
        [2.39289, 0.69587], [0.0, None], [None, 0.61234], [None, None]]
    for exclude_none in (False, True):
        wire = response.model_dump(mode="json", by_alias=True, exclude_none=exclude_none)
        assert wire["docs"] == docs
        assert json.loads(response.model_dump_json(by_alias=True, exclude_none=exclude_none))["docs"] == docs
    assert all("subqueryScores" not in document for document in response.documents)


def test_request_model_accepts_field_name_and_wire_name() -> None:
    typed: models.QueryCollectionRequestBodyTypedDict = {"query": HYBRID, "include_subquery_scores": True}
    by_name = models.QueryCollectionRequestBody.model_validate(typed)
    by_alias = models.QueryCollectionRequestBody.model_validate({"query": HYBRID, "includeSubqueryScores": True})
    assert by_name == by_alias
    assert by_name.include_subquery_scores is True


def test_server_rejects_other_queries_without_client_validation() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["includeSubqueryScores"] is True
        return httpx.Response(400, json={"message": "includeSubqueryScores requires a hybrid query"})

    with pytest.raises(errors.BadRequestError):
        _query(handler, False, True, query=KNN, include_subquery_scores=True)
