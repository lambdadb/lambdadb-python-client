"""Text field substring index settings and substring filter clauses at the wire boundary."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, List

import httpx
import pytest

from lambdadb import LambdaDB, models

SUBSTRING_CONFIGS: Dict[str, Any] = {
    "body": {"type": "text", "analyzers": ["english"], "substringIndex": True},
    "sku": {"type": "text", "analyzers": [], "substringIndex": True},
    "title": {"type": "text", "substringIndex": False},
    "meta": {
        "type": "object",
        "objectIndexConfigs": {"code": {"type": "text", "analyzers": [], "substringIndex": True}},
    },
}
CLAUSE = {"substring": {"field": "meta.code", "value": "A-1 / b", "ignoreCase": None}}


def _collection(index_configs: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "projectName": "project", "collectionName": "tickets", "indexConfigs": index_configs,
        "description": "", "tags": {}, "defaultBranchName": "main", "snapshotRetentionInDays": 1,
        "createdAt": 1788336000123, "updatedAt": 1788336000123, "numDocs": 0, "numPartitions": 1,
    }


def test_substring_index_is_kept_in_requests_and_omitted_when_none() -> None:
    created = models.CreateCollectionRequest(collection_name="tickets", index_configs=SUBSTRING_CONFIGS)
    assert created.model_dump(mode="json", by_alias=True)["indexConfigs"] == SUBSTRING_CONFIGS
    field = models.IndexConfigsText(type=models.TypeText.TEXT, analyzers=[], substring_index=True)
    assert field.model_dump(mode="json", by_alias=True) == {"type": "text", "analyzers": [], "substringIndex": True}
    unset = models.IndexConfigsText.model_validate({"type": "text", "substringIndex": None})
    assert unset.substring_index is None
    assert unset.model_dump(mode="json", by_alias=True) == {"type": "text"}


def test_schema_read_from_a_collection_is_sent_back_with_its_substring_index() -> None:
    sent: List[Dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method != "GET":
            sent.append(json.loads(request.read())["indexConfigs"])
        return httpx.Response(
            201 if request.method == "POST" else 200, json={"collection": _collection(SUBSTRING_CONFIGS)}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        sdk = LambdaDB(client=http, project_api_key="test-key")
        sdk.collections.create(collection_name="tickets", index_configs=SUBSTRING_CONFIGS)
        returned = sdk.collections.get(collection_name="tickets").collection.index_configs
        assert returned["body"].substring_index is True
        sdk.collections.update(collection_name="tickets", index_configs=returned)

    # Dropping the setting on update would ask the server to remove it, which it rejects.
    assert sent == [SUBSTRING_CONFIGS, SUBSTRING_CONFIGS]


def test_schema_read_from_a_branch_is_sent_back_with_its_substring_index() -> None:
    sent: List[Dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "PATCH":
            sent.append(json.loads(request.read())["indexConfigs"])
        branch = {
            "name": "main", "parentBranch": None, "headSnapshot": None, "parentSnapshot": None,
            "numDocs": 0, "dataUpdatedAt": None, "indexConfigs": SUBSTRING_CONFIGS, "createdAt": 1788336000000,
        }
        return httpx.Response(200, json={"branch": branch})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        branches = LambdaDB(client=http, project_api_key="test-key").collection("tickets").branches
        returned = branches.get("main").branch.index_configs
        branches.update("main", index_configs=returned)

    assert sent == [SUBSTRING_CONFIGS]


def test_substring_clause_is_sent_unchanged_in_queries_list_filters_and_deletes() -> None:
    bodies: Dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        operation = request.url.path.rsplit("/", 1)[-1]
        bodies[operation] = json.loads(request.read())
        if operation == "query":
            return httpx.Response(200, json={"took": 1, "total": 0, "docs": [], "isDocsInline": True})
        if operation == "list":
            return httpx.Response(200, json={"total": 0, "docs": [], "isDocsInline": True})
        return httpx.Response(202, json={"message": "accepted"})

    query = {"bool": [{**CLAUSE, "occur": "filter"}]}
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        coll = LambdaDB(client=http, project_api_key="test-key").collection("tickets")
        coll.query(query=query, size=5)
        coll.docs.list(filter_=CLAUSE)
        coll.docs.delete(query_filter=CLAUSE)

    assert bodies["query"]["query"] == query
    assert bodies["list"]["filter"] == CLAUSE
    assert bodies["delete"]["filter"] == CLAUSE


@pytest.mark.parametrize("async_mode", [False, True])
def test_list_pages_follow_the_token_through_short_and_empty_responses(async_mode: bool) -> None:
    responses = [
        {"docs": [{"id": "a"}], "nextPageToken": "token-1"},
        {"docs": [], "nextPageToken": "token-2"},
        {"docs": [{"id": "b"}]},
    ]
    tokens: List[Any] = []

    def handler(request: httpx.Request) -> httpx.Response:
        tokens.append(json.loads(request.read()).get("pageToken"))
        body = responses[len(tokens) - 1]
        return httpx.Response(200, json={"total": len(body["docs"]), "isDocsInline": True, **body})

    async def collect_async() -> Any:
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            coll = LambdaDB(async_client=http, project_api_key="test-key").collection("tickets")
            return [page async for page in coll.docs.list_pages_async(size=2, filter_=CLAUSE)]

    if async_mode:
        pages = asyncio.run(collect_async())
    else:
        with httpx.Client(transport=httpx.MockTransport(handler)) as http:
            coll = LambdaDB(client=http, project_api_key="test-key").collection("tickets")
            pages = list(coll.docs.list_pages(size=2, filter_=CLAUSE))

    assert pages == [[{"id": "a"}, {"id": "b"}]]
    assert tokens == [None, "token-1", "token-2"]
