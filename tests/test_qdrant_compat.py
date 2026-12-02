from __future__ import annotations

from types import MethodType, SimpleNamespace
from uuid import UUID

import pytest


class FakeIndexConfigModel:
    def __init__(self, data):
        self.data = data

    def model_dump(self, **kwargs):
        assert kwargs["mode"] == "json"
        return self.data


class FakeDocs:
    def __init__(self) -> None:
        self.upserts = []
        self.deletes = []
        self.fetches = []
        self.list_pages_calls = []
        self.lists = []

    def upsert(self, *, docs):
        self.upserts.append(docs)
        return SimpleNamespace(message="ok")

    def fetch(self, **kwargs):
        self.fetches.append(kwargs)
        return SimpleNamespace(
            results=[
                SimpleNamespace(
                    doc={
                        "id": "1",
                        "_qdrant_id": 1,
                        "_qdrant_vector": [0.1, 0.2],
                        "tenant": "acme",
                    }
                )
            ]
        )

    def delete(self, **kwargs):
        self.deletes.append(kwargs)
        return SimpleNamespace(message="ok")

    def list_pages(self, *, size):
        self.list_pages_calls.append({"size": size})
        yield [
            {
                "id": "1",
                "_qdrant_id": 1,
                "_qdrant_vector": [0.1, 0.2],
                "_qdrant_vector_title": [0.3, 0.4],
                "tenant": "acme",
            }
        ]

    def list(self, **kwargs):
        self.lists.append(kwargs)
        return SimpleNamespace(
            results=[
                {
                    "collection": "docs",
                    "doc": {
                        "id": "1",
                        "_qdrant_id": 1,
                        "_qdrant_vector": [0.1, 0.2],
                        "_qdrant_vector_title": [0.3, 0.4],
                        "tenant": "acme",
                    },
                }
            ],
            next_page_token="next-token",
        )


class FakeCollection:
    def __init__(self) -> None:
        self.docs = FakeDocs()
        self.queries = []

    def query(self, **kwargs):
        self.queries.append(kwargs)
        return SimpleNamespace(
            results=[
                SimpleNamespace(
                    score=0.9,
                    doc={
                        "id": "1",
                        "_qdrant_id": 1,
                        "_qdrant_vector": [0.1, 0.2],
                        "tenant": "acme",
                    },
                )
            ]
        )


class FakeCollections:
    def __init__(self) -> None:
        self.created = []
        self.deleted = []
        self.gets = []
        self.updated = []
        self.index_configs = {}
        self.num_docs = 12

    def create(self, **kwargs):
        self.created.append(kwargs)
        self.index_configs = kwargs.get("index_configs", {})
        return SimpleNamespace(collection=SimpleNamespace(collection_name=kwargs["collection_name"]))

    def delete(self, **kwargs):
        self.deleted.append(kwargs)
        return SimpleNamespace(message="ok")

    def get(self, **kwargs):
        self.gets.append(kwargs)
        return SimpleNamespace(collection=SimpleNamespace(num_docs=self.num_docs, index_configs=self.index_configs))

    def update(self, **kwargs):
        self.updated.append(kwargs)
        self.index_configs = kwargs.get("index_configs", {})
        return SimpleNamespace(collection=SimpleNamespace(collection_name=kwargs["collection_name"], index_configs=self.index_configs))


class FakeLambdaDB:
    def __init__(self) -> None:
        self.collections = FakeCollections()
        self._collections_by_name = {}

    def collection(self, name):
        if name not in self._collections_by_name:
            self._collections_by_name[name] = FakeCollection()
        return self._collections_by_name[name]


def test_qdrant_compat_imports() -> None:
    from lambdadb.compat.qdrant import QdrantClient, QdrantCompatClient, models
    from lambdadb.compat.qdrant.models import PointStruct

    assert QdrantClient is QdrantCompatClient
    assert models.PointStruct is PointStruct


def test_create_collection_maps_vector_params() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    assert client.create_collection(
        collection_name="docs",
        vectors_config=models.VectorParams(size=64, distance=models.Distance.EUCLID),
    )

    assert fake.collections.created == [
        {
            "collection_name": "docs",
            "index_configs": {
                "_qdrant_vector": {
                    "type": "vector",
                    "dimensions": 64,
                    "similarity": "euclidean",
                }
            },
        }
    ]


def test_create_collection_maps_payload_schema() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    assert client.create_collection(
        collection_name="docs",
        vectors_config=models.VectorParams(size=64, distance=models.Distance.COSINE),
        payload_schema={
            "tenant": models.PayloadSchemaType.KEYWORD,
            "views": models.PayloadSchemaType.INTEGER,
            "score": models.PayloadSchemaType.FLOAT,
            "active": models.PayloadSchemaType.BOOL,
        },
    )

    assert fake.collections.created[0]["index_configs"] == {
        "_qdrant_vector": {
            "type": "vector",
            "dimensions": 64,
            "similarity": "cosine",
        },
        "tenant": {"type": "keyword"},
        "views": {"type": "long"},
        "score": {"type": "double"},
        "active": {"type": "boolean"},
    }


@pytest.mark.parametrize("distance", ["Dot", "Manhattan"])
def test_create_collection_rejects_out_of_contract_distances(distance) -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    fake = FakeLambdaDB()
    with pytest.raises(UnsupportedQdrantFeatureError):
        QdrantCompatClient(fake).create_collection(
            collection_name="docs", vectors_config=models.VectorParams(size=64, distance=distance)
        )
    assert fake.collections.created == []


@pytest.mark.parametrize("dimensions", [1, 63, 4097])
def test_qdrant_vector_params_follow_public_dimension_bounds(dimensions) -> None:
    from pydantic import ValidationError
    from lambdadb.compat.qdrant import models

    with pytest.raises(ValidationError):
        models.VectorParams(size=dimensions)


def test_get_collection_rejects_out_of_contract_similarity() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    fake = FakeLambdaDB()
    fake.collections.index_configs = {"_qdrant_vector": {
        "type": "vector", "dimensions": 64, "similarity": "dot_product",
    }}
    with pytest.raises(UnsupportedQdrantFeatureError):
        QdrantCompatClient(fake).get_collection(collection_name="docs")


def test_get_collection_returns_qdrant_style_vector_config() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    fake.collections.index_configs = {
        "_qdrant_vector": {
            "type": "vector",
            "dimensions": 64,
            "similarity": "cosine",
        }
    }
    client = QdrantCompatClient(fake)

    collection = client.get_collection(collection_name="docs")

    assert collection.config.params.vectors == models.VectorParams(
        size=64,
        distance=models.Distance.COSINE,
    )


def test_create_payload_index_merges_existing_index_configs() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    fake.collections.num_docs = 0
    fake.collections.index_configs = {
        "_qdrant_vector": {
            "type": "vector",
            "dimensions": 64,
            "similarity": "cosine",
        }
    }
    client = QdrantCompatClient(fake)

    assert client.create_payload_index(
        collection_name="docs",
        field_name="tenant",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )

    assert fake.collections.updated == [
        {
            "collection_name": "docs",
            "index_configs": {
                "_qdrant_vector": {
                    "type": "vector",
                    "dimensions": 64,
                    "similarity": "cosine",
                },
                "tenant": {"type": "keyword"},
            },
        }
    ]


def test_create_payload_index_rejects_non_empty_collection() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    fake = FakeLambdaDB()
    fake.collections.num_docs = 3
    fake.collections.index_configs = {
        "_qdrant_vector": {
            "type": "vector",
            "dimensions": 64,
            "similarity": "cosine",
        }
    }
    client = QdrantCompatClient(fake)

    with pytest.raises(UnsupportedQdrantFeatureError, match="only supported for empty"):
        client.create_payload_index(
            collection_name="docs",
            field_name="tenant",
            field_schema=models.PayloadSchemaType.KEYWORD,
        )

    assert fake.collections.updated == []


def test_create_payload_index_is_idempotent_for_existing_index_on_non_empty_collection() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    fake.collections.num_docs = 3
    fake.collections.index_configs = {
        "_qdrant_vector": {
            "type": "vector",
            "dimensions": 64,
            "similarity": "cosine",
        },
        "tenant": {"type": "keyword"},
    }
    client = QdrantCompatClient(fake)

    assert client.create_payload_index(
        collection_name="docs",
        field_name="tenant",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )

    assert fake.collections.updated == []


def test_create_payload_index_normalizes_existing_index_models() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    fake.collections.num_docs = 3
    fake.collections.index_configs = {
        "tenant": FakeIndexConfigModel({"type": "keyword"}),
    }
    client = QdrantCompatClient(fake)

    assert client.create_payload_index(
        collection_name="docs",
        field_name="tenant",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )

    assert fake.collections.updated == []


@pytest.mark.parametrize("num_docs", [0, 3])
def test_create_payload_index_accepts_existing_text_field_with_substring_index(num_docs: int) -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    fake.collections.num_docs = num_docs
    fake.collections.index_configs = {"body": {"type": "text", "substringIndex": True}}
    client = QdrantCompatClient(fake)

    assert client.create_payload_index(
        collection_name="docs",
        field_name="body",
        field_schema=models.PayloadSchemaType.TEXT,
    )

    assert fake.collections.updated == []


def test_upsert_maps_points_to_documents() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)
    result = client.upsert(
        collection_name="docs",
        points=[
            models.PointStruct(
                id=1,
                vector=[0.1, 0.2],
                payload={"tenant": "acme"},
            )
        ],
    )

    assert result.status == models.UpdateStatus.COMPLETED
    assert fake.collection("docs").docs.upserts == [
        [
            {
                "id": "1",
                "_qdrant_id": 1,
                "_qdrant_vector": [0.1, 0.2],
                "tenant": "acme",
            }
        ]
    ]


def test_upload_helpers_keep_qdrant_parallel_and_retry_arguments() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    client.upload_points(
        collection_name="docs",
        points=[models.PointStruct(id=1, vector=[0.1, 0.2])],
        parallel=2,
        max_retries=3,
    )
    client.upload_collection(
        collection_name="docs",
        vectors=[[0.3, 0.4]],
        ids=[2],
        parallel=2,
        max_retries=3,
    )

    uploaded_ids = [
        batch[0]["_qdrant_id"] for batch in fake.collection("docs").docs.upserts
    ]
    assert uploaded_ids == [1, 2]


def test_upsert_rejects_reserved_payload_fields() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import QdrantCompatValidationError

    client = QdrantCompatClient(FakeLambdaDB())

    with pytest.raises(QdrantCompatValidationError):
        client.upsert(
            collection_name="docs",
            points=[
                models.PointStruct(
                    id=1,
                    vector=[0.1],
                    payload={"_qdrant_vector": [0.2]},
                )
            ],
        )


def test_query_points_maps_vector_and_filter() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    response = client.query_points(
        collection_name="docs",
        query=[0.1, 0.2],
        query_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="tenant",
                    match=models.MatchValue(value="acme"),
                )
            ],
            must_not=[
                models.FieldCondition(
                    key="status",
                    match=models.MatchValue(value="deleted"),
                )
            ],
        ),
        limit=5,
        with_vectors=True,
    )

    assert response.points[0].id == 1
    assert response.points[0].payload == {"tenant": "acme"}
    assert response.points[0].vector == [0.1, 0.2]
    assert fake.collection("docs").queries == [
        {
            "query": {
                "knn": {
                    "field": "_qdrant_vector",
                    "k": 5,
                    "queryVector": [0.1, 0.2],
                    "filter": {
                        "bool": [
                            {
                                "queryString": {"query": "tenant:acme"},
                                "occur": "filter",
                            },
                            {
                                "queryString": {"query": "status:deleted"},
                                "occur": "must_not",
                            },
                        ]
                    },
                }
            },
            "size": 5,
            "consistent_read": True,
            "include_vectors": True,
        }
    ]


def test_match_text_maps_to_lambdadb_text_filter_terms() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    client.query_points(
        collection_name="docs",
        query=[0.1, 0.2],
        query_filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="body",
                    match=models.MatchText(text="serverless database"),
                )
            ],
        ),
    )

    assert fake.collection("docs").queries[0]["query"]["knn"]["filter"] == {
        "bool": [
            {"queryString": {"query": "body:serverless"}, "occur": "filter"},
            {"queryString": {"query": "body:database"}, "occur": "filter"},
        ]
    }


def _run_filter_operation(client, operation, qdrant_filter):
    if operation == "query_points":
        return client.query_points("docs", [0.1, 0.2], query_filter=qdrant_filter)
    if operation == "scroll":
        return client.scroll("docs", scroll_filter=qdrant_filter)
    return client.delete("docs", points_selector={"filter": qdrant_filter})


@pytest.mark.parametrize("operation", ["query_points", "scroll", "delete"])
def test_single_exclusion_is_preserved(operation) -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient

    fake = FakeLambdaDB()
    _run_filter_operation(
        QdrantCompatClient(fake),
        operation,
        {"must_not": [{"key": "status", "match": {"value": "deleted"}}]},
    )

    collection = fake.collection("docs")
    if operation == "query_points":
        request_filter = collection.queries[0]["query"]["knn"]["filter"]
    elif operation == "scroll":
        request_filter = collection.docs.lists[0]["filter_"]
    else:
        request_filter = collection.docs.deletes[0]["filter_"]
    assert request_filter == {
        "bool": [
            {"queryString": {"query": "*:*"}, "occur": "filter"},
            {"queryString": {"query": "status:deleted"}, "occur": "must_not"},
        ],
    }


def test_qdrant_filter_keeps_each_condition_grouped() -> None:
    from lambdadb.compat.qdrant import models
    from lambdadb.compat.qdrant.filters import filter_to_lambdadb

    qdrant_filter = models.Filter(
        must=[
            models.FieldCondition(key="tag", match=models.MatchAny(any=["python", "sdk"])),
            models.HasIdCondition(has_id=[1, 2**64 - 1]),
        ],
        should=[
            models.FieldCondition(key="count", range=models.Range(gt=-1, lte=10)),
            models.FieldCondition(key="status", match=models.MatchValue(value="public")),
        ],
        must_not=[
            models.FieldCondition(key="body", match=models.MatchText(text="test fixture")),
        ],
    )

    assert filter_to_lambdadb(qdrant_filter) == {
        "bool": [
            {"bool": [
                {"queryString": {"query": "tag:python"}, "occur": "should"},
                {"queryString": {"query": "tag:sdk"}, "occur": "should"},
            ], "occur": "filter"},
            {"bool": [
                {"queryString": {"query": "id:1"}, "occur": "should"},
                {"queryString": {"query": "id:18446744073709551615"}, "occur": "should"},
            ], "occur": "filter"},
            {"bool": [
                {"queryString": {"query": "count:{-1 TO 10]"}, "occur": "should"},
                {"queryString": {"query": "status:public"}, "occur": "should"},
            ], "occur": "filter"},
            {"bool": [
                {"queryString": {"query": "body:test"}, "occur": "filter"},
                {"queryString": {"query": "body:fixture"}, "occur": "filter"},
            ], "occur": "must_not"},
        ],
    }


@pytest.mark.parametrize(
    ("value", "wire_query"),
    [
        ("*", 'tag:"*"'),
        ("OR", 'tag:"OR"'),
        ('a"b\\c', r'tag:"a\"b\\c"'),
        (-(2**63), 'tag:"-9223372036854775808"'),
        (False, "tag:false"),
    ],
)
def test_qdrant_match_values_are_literal(value, wire_query) -> None:
    from lambdadb.compat.qdrant.filters import filter_to_lambdadb

    qdrant_filter = {"must": [{"key": "tag", "match": {"value": value}}]}

    assert filter_to_lambdadb(qdrant_filter) == {"queryString": {"query": wire_query}}


def test_qdrant_filter_accepts_unicode_field_and_datetime_bounds() -> None:
    from lambdadb.compat.qdrant.filters import filter_to_lambdadb

    qdrant_filter = {
        "must": [{"key": "메타데이터.timestamp", "range": {"gte": "2026-11-01T00:00:00.001Z"}}],
    }

    assert filter_to_lambdadb(qdrant_filter) == {
        "queryString": {"query": '메타데이터.timestamp:["2026-11-01T00:00:00.001Z" TO *]'},
    }


@pytest.mark.parametrize("operation", ["query_points", "scroll", "delete"])
@pytest.mark.parametrize(
    "qdrant_filter",
    [
        {"must": [{"key": "region", "match": {"value": "west"}, "geo_radius": {"radius": 5}}]},
        {"must": [{"key": "tag", "match": {"value": "python", "text": "sdk"}}]},
        {"must": [{"key": "tag", "match": {"value": "python", "prefix": "py"}}]},
        {"must": [{"key": "count", "match": {"value": 2}, "range": {"gt": 3}}]},
        {"must": [{"key": "count", "range": {"gt": 2, "gte": 3}}]},
        {"must": [{"key": "timestamp", "range": {"gt": "2026-11-01T00:00:00.0001Z"}}]},
        {"must": [{"key": "tag", "match": {"except": ["test"]}}]},
        {"must_not": [{"key": "tag", "match": {"except": ["test"]}}]},
        {"must": [{"key": "tag", "match": {"any": []}}]},
        {"must": [{"key": "body", "match": {"text": "database-vectors"}}]},
        {"must": [{"has_id": []}]},
        {"must": [{"has_id": [True]}]},
        {"must": [{"key": "tag:*", "match": {"value": "python"}}]},
        {"must": [{"must": [{"has_id": [1]}]}]},
        {"should": []},
        {"must": [{"has_id": [1]}], "min_should": {"conditions": [], "min_count": 1}},
    ],
)
def test_invalid_qdrant_filters_fail_before_dispatch(operation, qdrant_filter) -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient
    from lambdadb.compat.qdrant.errors import QdrantCompatError

    fake = FakeLambdaDB()
    with pytest.raises(QdrantCompatError):
        _run_filter_operation(QdrantCompatClient(fake), operation, qdrant_filter)
    assert not fake._collections_by_name


def test_model_conditions_preserve_unsupported_fields_for_validation() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    class GeoFieldCondition(models.FieldCondition):
        geo_radius: dict

    qdrant_filter = models.Filter(
        must=[
            GeoFieldCondition(
                key="region",
                match=models.MatchValue(value="west"),
                geo_radius={"radius": 5},
            ),
        ],
    )
    fake = FakeLambdaDB()
    with pytest.raises(UnsupportedQdrantFeatureError, match="geo_radius"):
        QdrantCompatClient(fake).delete("docs", filter=qdrant_filter)
    assert not fake._collections_by_name


def test_empty_qdrant_filter_remains_unfiltered_for_reads() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)
    client.query_points("docs", [0.1, 0.2], query_filter=models.Filter(must=[], must_not=[]))
    client.scroll("docs", scroll_filter={})
    with pytest.raises(UnsupportedQdrantFeatureError, match="delete requires"):
        client.delete("docs", filter={})

    collection = fake.collection("docs")
    assert "filter" not in collection.queries[0]["query"]["knn"]
    assert collection.docs.lists[0]["filter_"] is None
    assert not collection.docs.deletes


def test_payload_and_vector_selectors_map_to_fields_and_response() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient

    fake = FakeLambdaDB()
    collection = fake.collection("docs")

    def query(self, **kwargs):
        self.queries.append(kwargs)
        return SimpleNamespace(
            results=[
                SimpleNamespace(
                    score=0.9,
                    doc={
                        "id": "1",
                        "_qdrant_id": 1,
                        "_qdrant_vector": [0.1, 0.2],
                        "_qdrant_vector_title": [0.3, 0.4],
                        "tenant": "acme",
                        "hidden": "value",
                    },
                )
            ]
        )

    collection.query = MethodType(query, collection)
    client = QdrantCompatClient(fake)

    response = client.query_points(
        collection_name="docs",
        query=[0.1, 0.2],
        limit=1,
        with_payload=["tenant"],
        with_vectors=["title"],
    )

    assert response.points[0].payload == {"tenant": "acme"}
    assert response.points[0].vector == {"title": [0.3, 0.4]}
    assert collection.queries[0]["fields"] == {
        "include": ["_qdrant_id", "tenant", "_qdrant_vector_title"]
    }
    assert collection.queries[0]["include_vectors"] is True

    records = client.retrieve(
        collection_name="docs",
        ids=[1],
        with_payload=["tenant"],
        with_vectors=False,
    )

    assert records[0].payload == {"tenant": "acme"}
    assert records[0].vector is None
    assert collection.docs.fetches[-1] == {
        "ids": ["1"],
        "consistent_read": True,
        "include_vectors": False,
        "fields": {"include": ["_qdrant_id", "tenant"]},
    }


def test_scroll_maps_list_documents_and_applies_selectors() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    records, next_page = client.scroll(
        collection_name="docs",
        limit=3,
        with_payload=["tenant"],
        with_vectors=["title"],
    )

    assert next_page == "next-token"
    assert records[0].id == 1
    assert records[0].payload == {"tenant": "acme"}
    assert records[0].vector == {"title": [0.3, 0.4]}
    assert fake.collection("docs").docs.lists == [
        {
            "size": 3,
            "page_token": None,
            "filter_": None,
            "fields": {"include": ["_qdrant_id", "tenant", "_qdrant_vector_title"]},
            "include_vectors": True,
        }
    ]


def test_retrieve_and_delete_by_ids() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    records = client.retrieve(collection_name="docs", ids=[1], with_vectors=True)
    delete_result = client.delete(collection_name="docs", points_selector=[1])

    docs = fake.collection("docs").docs
    assert records[0].id == 1
    assert records[0].payload == {"tenant": "acme"}
    assert records[0].vector == [0.1, 0.2]
    assert docs.fetches == [{"ids": ["1"], "consistent_read": True, "include_vectors": True}]
    assert docs.deletes == [{"ids": ["1"]}]
    assert delete_result.status == "completed"


def test_delete_by_filter() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)

    result = client.delete(
        collection_name="docs",
        filter=models.Filter(
            must=[
                models.FieldCondition(
                    key="tenant",
                    match=models.MatchValue(value="acme"),
                )
            ]
        ),
    )
    result_from_selector = client.delete(
        collection_name="docs",
        points_selector={
            "filter": {
                "must": [
                    {
                        "key": "status",
                        "match": {"value": "archived"},
                    }
                ]
            }
        },
    )

    assert result.status == "completed"
    assert result_from_selector.status == "completed"
    assert fake.collection("docs").docs.deletes == [
        {"filter_": {"queryString": {"query": "tenant:acme"}}},
        {"filter_": {"queryString": {"query": "status:archived"}}},
    ]


def test_qdrant_delete_accepts_typed_uuid_id_selector() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    class PointIdsList(models.CompatModel):
        points: list[UUID]
        shard_key: str | None = None

    point_id = UUID("119cf4ee-e06a-4872-9e38-e4b5b46e1ebe")
    fake = FakeLambdaDB()
    QdrantCompatClient(fake).delete("docs", points_selector=PointIdsList(points=[point_id]))

    assert fake.collection("docs").docs.deletes == [{"ids": [str(point_id)]}]


@pytest.mark.parametrize(
    "options",
    [
        {"points_selector": {"filter": {}, "ids": [1]}},
        {"points_selector": {"filter": {"must": [{"has_id": [1]}]}, "shard_key": "tenant-a"}},
        {"points_selector": {"filter": {}}, "filter": {"must": [{"has_id": [1]}]}},
        {"points_selector": [1], "filter": {"must": [{"has_id": [2]}]}},
        {"ids": [1], "shard_key_selector": "tenant-a"},
        {"filter": {"must": [{"has_id": [1]}]}, "shard_key": "tenant-a"},
        {"ids": []},
        {"ids": [""]},
        {"ids": [None]},
        {"ids": [True]},
        {"ids": [1.0]},
        {"ids": [-1]},
        {"ids": [2**64]},
    ],
)
def test_delete_rejects_conflicting_or_unsupported_scope(options) -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient
    from lambdadb.compat.qdrant.errors import QdrantCompatError

    fake = FakeLambdaDB()
    with pytest.raises(QdrantCompatError):
        QdrantCompatClient(fake).delete("docs", **options)
    assert not fake._collections_by_name


def test_filtered_scroll_maps_extended_list_documents() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)
    filt = models.Filter(must=[models.FieldCondition(key="tenant", match=models.MatchValue(value="acme"))])

    records, next_page = client.scroll(collection_name="docs", scroll_filter=filt, offset="page-1")

    assert next_page == "next-token"
    assert records[0].payload == {"tenant": "acme"}
    assert fake.collection("docs").docs.lists == [
        {
            "size": 10,
            "page_token": "page-1",
            "filter_": {"queryString": {"query": "tenant:acme"}},
            "fields": None,
            "include_vectors": False,
        }
    ]


def test_scroll_rejects_qdrant_point_id_offset() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    client = QdrantCompatClient(FakeLambdaDB())

    with pytest.raises(UnsupportedQdrantFeatureError, match="point-id scroll offsets"):
        client.scroll(collection_name="docs", offset=1)


def test_filtered_count_is_not_implemented() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    client = QdrantCompatClient(FakeLambdaDB())
    filt = models.Filter(must=[models.FieldCondition(key="tenant", match=models.MatchValue(value="acme"))])

    with pytest.raises(UnsupportedQdrantFeatureError):
        client.count(collection_name="docs", count_filter=filt)


@pytest.mark.parametrize("use_object", [False, True], ids=["mapping", "object"])
def test_payload_schema_preserves_all_text_presets(use_object) -> None:
    from lambdadb import models as sdk_models
    from lambdadb.compat.qdrant.conversions import payload_schema_to_index_configs

    names = [name.value for name in sdk_models.Analyzer]
    schema = {"type": "text", "analyzers": names}
    raw = SimpleNamespace(**schema) if use_object else schema
    assert payload_schema_to_index_configs({"body": raw}) == {"body": schema}
    assert payload_schema_to_index_configs({"body": {"type": "text"}}) == {
        "body": {"type": "text"}
    }
    assert payload_schema_to_index_configs({"tag": {"type": "keyword"}}) == {
        "tag": {"type": "keyword"}
    }


@pytest.mark.parametrize("option", ["tokenizer", "lowercase", "stopwords", "pattern", "filters"])
@pytest.mark.parametrize("use_object", [False, True], ids=["mapping", "object"])
def test_payload_schema_rejects_unsupported_analyzer_options(option, use_object) -> None:
    from lambdadb.compat.qdrant.conversions import payload_schema_to_index_configs
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    schema = {"type": "text", "analyzers": ["pattern"], option: "custom"}
    raw = SimpleNamespace(**schema) if use_object else schema
    with pytest.raises(UnsupportedQdrantFeatureError, match=option):
        payload_schema_to_index_configs({"body": raw})


@pytest.mark.parametrize("names", [["UNKNOWN"], ["Simple"], [{"type": "custom"}]])
def test_payload_schema_rejects_invalid_analyzer_values(names) -> None:
    from pydantic import ValidationError
    from lambdadb.compat.qdrant.conversions import payload_schema_to_index_configs

    with pytest.raises(ValidationError):
        payload_schema_to_index_configs({"body": {"type": "text", "analyzers": names}})


def test_payload_schema_rejects_analyzers_on_keyword_field() -> None:
    from lambdadb.compat.qdrant.conversions import payload_schema_to_index_configs
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    with pytest.raises(UnsupportedQdrantFeatureError, match="only on text"):
        payload_schema_to_index_configs({"tag": {"type": "keyword", "analyzers": ["keyword"]}})


def test_create_collection_passes_text_analyzers() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient, models

    fake = FakeLambdaDB()
    client = QdrantCompatClient(fake)
    client.create_collection(
        collection_name="docs",
        vectors_config=models.VectorParams(size=64, distance=models.Distance.COSINE),
        payload_schema={"body": {"type": "text", "analyzers": ["keyword", "tamil"]}},
    )
    assert fake.collections.created[0]["index_configs"]["body"] == {
        "type": "text", "analyzers": ["keyword", "tamil"]
    }


def test_create_payload_index_passes_text_analyzers() -> None:
    from lambdadb.compat.qdrant import QdrantCompatClient

    fake = FakeLambdaDB()
    fake.collections.num_docs = 0
    client = QdrantCompatClient(fake)
    schema = {"type": "text", "analyzers": ["keyword", "nepali"]}
    assert client.create_payload_index(
        collection_name="docs", field_name="body", field_schema=schema
    )
    assert fake.collections.updated[0]["index_configs"]["body"] == schema


def test_payload_schema_validates_pydantic_options() -> None:
    from pydantic import BaseModel
    from lambdadb.compat.qdrant.conversions import payload_schema_to_index_configs
    from lambdadb.compat.qdrant.errors import UnsupportedQdrantFeatureError

    class TextSchema(BaseModel):
        type: str = "text"
        tokenizer: str = "word"
        lowercase: bool = False

    with pytest.raises(UnsupportedQdrantFeatureError, match="lowercase, tokenizer"):
        payload_schema_to_index_configs({"body": TextSchema()})
