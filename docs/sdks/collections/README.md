# Collections

## Overview

### Available Operations

* [list](#list) - List one page of collections in an existing project.
* [list_pages](#list_pages) - Iterate pages of collections (each page up to `size`).
* [iter_all](#iter_all) - Iterate over all collections (handles pagination).
* [create](#create) - Create a collection.
* [delete](#delete) - Delete an existing collection.
* [get](#get) - Get metadata of an existing collection.
* [update](#update) - Configure a collection: description, metadata tags and snapshot retention.
* [query](#query) - Search a collection with a query and return the most similar documents.

## list

List collections in an existing project, one page at a time in name order. A
response with more collections to return carries `next_page_token`; pass it as
`page_token` to get the next page, or use [list_pages](#list_pages) or
[iter_all](#iter_all). `size` and `page_token` are sent only when set, and an
empty `page_token` is not sent, because the server rejects it. An out-of-range
`size` raises a Pydantic `ValidationError` before any request is sent; a
malformed token returns `BadRequestError`.

### Example Usage

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.list()
    print(res)
```

### Parameters

| Parameter                                                           | Type                                                                | Required                                                            | Description                                                         |
| ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `size`                                                              | *Optional[int]*                                                     | :heavy_minus_sign:                                                  | Max number of collections to return at once (1-100). The server defaults to 10 when omitted. |
| `page_token`                                                        | *Optional[str]*                                                     | :heavy_minus_sign:                                                  | Opaque token returned by the previous page. Omit it for the first page. |
| `retries`                                                           | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)    | :heavy_minus_sign:                                                  | Configuration to override the default retry behavior of the client. |

### Response

**[models.ListCollectionsResponse](../../models/listcollectionsresponse.md)**

### Errors

| Error Type                   | Status Code                  | Content Type                 |
| ---------------------------- | ---------------------------- | ---------------------------- |
| errors.BadRequestError       | 400                          | application/json             |
| errors.UnauthenticatedError  | 401                          | application/json             |
| errors.ResourceNotFoundError | 404                          | application/json             |
| errors.TooManyRequestsError  | 429                          | application/json             |
| errors.InternalServerError   | 500                          | application/json             |
| errors.APIError              | 4XX, 5XX                     | \*/\*                        |

## list_pages

Iterate pages of collections (each page has up to `size` collections). Uses `next_page_token` internally.

### Example Usage

```python
for page in client.collections.list_pages(size=10):
    for coll in page:
        print(coll.collection_name, coll.created_at_dt)
```

### Parameters

| Parameter | Type | Required | Description |
| --------- | ---- | -------- | ----------- |
| `size` | *int* | :heavy_minus_sign: | Max collections per page (default 100). |
| `retries` | ... | :heavy_minus_sign: | Override retry behavior. |
| `server_url` | *Optional[str]* | :heavy_minus_sign: | Override server URL. |
| `timeout_ms` | *Optional[int]* | :heavy_minus_sign: | Request timeout (ms). |
| `http_headers` | *Optional[Mapping]* | :heavy_minus_sign: | Additional headers. |

## iter_all

Iterate over all collections in the project. Handles pagination internally.

### Example Usage

```python
for coll in client.collections.iter_all(page_size=50):
    print(coll.collection_name)
```

### Parameters

| Parameter | Type | Required | Description |
| --------- | ---- | -------- | ----------- |
| `page_size` | *int* | :heavy_minus_sign: | Collections per internal page (default 100). |
| `retries` | ... | :heavy_minus_sign: | Override retry behavior. |
| `server_url` | *Optional[str]* | :heavy_minus_sign: | Override server URL. |
| `timeout_ms` | *Optional[int]* | :heavy_minus_sign: | Request timeout (ms). |
| `http_headers` | *Optional[Mapping]* | :heavy_minus_sign: | Additional headers. |

## create

Create a collection. The response returns the created collection in the same
shape as [get](#get), including the normalized `index_configs` of its main
Branch.

### Example Usage

```python
from lambdadb import LambdaDB, models

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.create(
        collection_name="example-collection-name",
        index_configs={
            "example-field1": {
                "type": models.TypeText.TEXT,
                "analyzers": [models.Analyzer.ENGLISH],
                "description": "Book title as printed on the cover",
            },
            "example-field2": {"type": models.TypeVector.VECTOR, "dimensions": 128, "similarity": models.Similarity.COSINE},
            "body": {"type": models.TypeText.TEXT, "analyzers": [models.Analyzer.ENGLISH]},
            "bodyEmbedding": {
                "type": models.TypeVector.VECTOR,
                "managedEmbedding": True,
                "embedding": {
                    "provider": models.Provider.OPENAI,
                    "model": "text-embedding-3-small",
                    "sourceField": "body",
                },
            },
        },
        description="Product catalog",
        tags={"environment": "production"},
        snapshot_retention_in_days=30,
    )
    print(res)
```

### Parameters

| Parameter                                                                               | Type                                                                                    | Required                                                                                | Description                                                                             |
| --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `collection_name`                                                                       | *str*                                                                                   | :heavy_check_mark:                                                                      | Collection name must be unique within a project and the supported maximum length is 52. |
| `index_configs`                                                                         | Dict[str, [models.IndexConfigsUnion](../../models/indexconfigsunion.md)]                | :heavy_check_mark:                                                                      | Nonempty collection index configuration. Each field accepts an optional `description` (up to 255 characters). |
| `partition_config`                                                                      | [Optional[models.PartitionConfig]](../../models/partitionconfig.md)                     | :heavy_minus_sign:                                                                      | N/A                                                                                     |
| `description`                                                                           | *Optional[str]*                                                                         | :heavy_minus_sign:                                                                      | Collection description.                                                                |
| `tags`                                                                                  | *Optional[Dict[str, str]]*                                                              | :heavy_minus_sign:                                                                      | Up to five metadata tags; values must contain a non-whitespace character.              |
| `snapshot_retention_in_days`                                                            | *Optional[int]*                                                                         | :heavy_minus_sign:                                                                      | Snapshot retention from 1 through 31 days.                                             |
| `retries`                                                                               | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)                        | :heavy_minus_sign:                                                                      | Configuration to override the default retry behavior of the client.                     |

### Response

**[models.CreateCollectionResponse](../../models/createcollectionresponse.md)**

### Errors

| Error Type                        | Status Code                       | Content Type                      |
| --------------------------------- | --------------------------------- | --------------------------------- |
| errors.BadRequestError            | 400                               | application/json                  |
| errors.UnauthenticatedError       | 401                               | application/json                  |
| errors.ResourceAlreadyExistsError | 409                               | application/json                  |
| errors.TooManyRequestsError       | 429                               | application/json                  |
| errors.InternalServerError        | 500                               | application/json                  |
| errors.APIError                   | 4XX, 5XX                          | \*/\*                             |

## delete

Delete an existing collection.

### Example Usage

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.delete(collection_name="my_collection")
    print(res)
```

### Parameters

| Parameter                                                           | Type                                                                | Required                                                            | Description                                                         |
| ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `collection_name`                                                   | *str*                                                               | :heavy_check_mark:                                                  | Collection name.                                                    |
| `retries`                                                           | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)    | :heavy_minus_sign:                                                  | Configuration to override the default retry behavior of the client. |

### Response

**[models.MessageResponse](../../models/messageresponse.md)**

### Errors

| Error Type                   | Status Code                  | Content Type                 |
| ---------------------------- | ---------------------------- | ---------------------------- |
| errors.UnauthenticatedError  | 401                          | application/json             |
| errors.ResourceNotFoundError | 404                          | application/json             |
| errors.TooManyRequestsError  | 429                          | application/json             |
| errors.InternalServerError   | 500                          | application/json             |
| errors.APIError              | 4XX, 5XX                     | \*/\*                        |

## get

Get metadata of an existing collection.

### Example Usage

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.get(collection_name="my_collection")
    print(res)
```

### Parameters

| Parameter                                                           | Type                                                                | Required                                                            | Description                                                         |
| ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- | ------------------------------------------------------------------- |
| `collection_name`                                                   | *str*                                                               | :heavy_check_mark:                                                  | Collection name.                                                    |
| `retries`                                                           | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)    | :heavy_minus_sign:                                                  | Configuration to override the default retry behavior of the client. |

### Response

**[models.GetCollectionResponse](../../models/getcollectionresponse.md)**

### Errors

| Error Type                   | Status Code                  | Content Type                 |
| ---------------------------- | ---------------------------- | ---------------------------- |
| errors.UnauthenticatedError  | 401                          | application/json             |
| errors.ResourceNotFoundError | 404                          | application/json             |
| errors.TooManyRequestsError  | 429                          | application/json             |
| errors.InternalServerError   | 500                          | application/json             |
| errors.APIError              | 4XX, 5XX                     | \*/\*                        |

## update

Configure a collection: description, metadata tags and snapshot retention.
`index_configs` on this method is deprecated: it updates the default `main`
Branch's schema only, exactly as
`client.collection(name).branches.update("main", index_configs=...)` does. It
still works; use the [Branch update](../versioning/README.md#branch-schema)
instead. The response keeps returning the default Branch's `index_configs`.

### Example Usage

```python
from lambdadb import LambdaDB, models

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    res = client.collections.update(
        collection_name="my_collection",
        description="Updated product catalog",
        tags={"environment": "production"},
        snapshot_retention_in_days=14,
    )
    print(res)

    # Schema changes go through the Branch update.
    # Preserve existing fields/settings; nested children may be added.
    branch = client.collection("my_collection").branches.update(
        "main",
        index_configs={
            "example-field1": {"type": models.TypeText.TEXT, "analyzers": [models.Analyzer.ENGLISH]},
            "example-field2": {"type": models.TypeVector.VECTOR, "dimensions": 128, "similarity": models.Similarity.COSINE},
            "example-field3": {"type": models.Type.KEYWORD},
        },
    )
```

### Parameters

| Parameter                                                                | Type                                                                     | Required                                                                 | Description                                                              |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------ | ------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| `collection_name`                                                        | *str*                                                                    | :heavy_check_mark:                                                       | Collection name.                                                         |
| `index_configs` | Dict[str, [models.IndexConfigsUnion](../../models/indexconfigsunion.md)], `None`, or `Unset` | :heavy_minus_sign: | **Deprecated**: updates the default `main` Branch only; use `branches.update("main", index_configs=...)`. Nonempty complete schema; preserve existing fields/settings. New fields may be added at any object depth. Only a field's optional `description` may change: omitted keeps the stored one, `""` clears it, and a new value replaces it without reindexing. The server-managed `id` (`{"type": "keyword"}`) may be omitted or sent back as returned by `get()`. `None` leaves it unchanged. |
| `description` | `str`, `None`, or `Unset` | :heavy_minus_sign: | Replacement description. Empty clears it; `None` leaves it unchanged. |
| `tags` | `Dict[str, str]`, `None`, or `Unset` | :heavy_minus_sign: | Replaces all metadata tags. `{}` clears them; `None` leaves them unchanged. |
| `snapshot_retention_in_days` | `int`, `None`, or `Unset` | :heavy_minus_sign: | Retention from 1 through 31 days. `None` leaves it unchanged. |
| `retries`                                                                | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)         | :heavy_minus_sign:                                                       | Configuration to override the default retry behavior of the client.      |

### Response

**[models.UpdateCollectionResponse](../../models/updatecollectionresponse.md)**

### Errors

| Error Type                   | Status Code                  | Content Type                 |
| ---------------------------- | ---------------------------- | ---------------------------- |
| errors.BadRequestError       | 400                          | application/json             |
| errors.UnauthenticatedError  | 401                          | application/json             |
| errors.ResourceNotFoundError | 404                          | application/json             |
| errors.TooManyRequestsError  | 429                          | application/json             |
| errors.InternalServerError   | 500                          | application/json             |
| errors.APIError              | 4XX, 5XX                     | \*/\*                        |

## query

Search a collection with a query and return the most similar documents.

### Example Usage

```python
from lambdadb import LambdaDB

with LambdaDB(
    project_api_key="<YOUR_PROJECT_API_KEY>",
    base_url="https://api.lambdadb.ai",
    project_name="playground",
) as client:
    coll = client.collection("my_collection")
    res = coll.query(query={"queryString": {"query": "example-field1:example-value"}}, size=2)
    print(res)
```

### Parameters

| Parameter                                                                                                                                                                                                                   | Type                                                                                                                                                                                                                        | Required                                                                                                                                                                                                                    | Description                                                                                                                                                                                                                 |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `collection_name`                                                                                                                                                                                                           | *str*                                                                                                                                                                                                                       | :heavy_check_mark:                                                                                                                                                                                                          | Collection name.                                                                                                                                                                                                            |
| `query`                                                                                                                                                                                                                     | Dict[str, *Any*]                                                                                                                                                                                                            | :heavy_check_mark:                                                                                                                                                                                                          | Query object. A substring clause is accepted in any clause position. |
| `candidate_size` | *Optional[int]* | :heavy_minus_sign: | Bayesian budget without rerank: size <= candidate_size <= 1000. With rerank, omit and use rerank.candidate_size. Unsupported for other queries. |
| `include_subquery_scores` | *Optional[bool]* | :heavy_minus_sign: | Set to `True` to return `subquery_scores`, the retrieval score of each hybrid subquery, with every result. Requires a top-level hybrid query (`rrf`, `bayesian`, `mm`, or `l2`); the server rejects other queries with HTTP 400. Not sent when omitted. |
| `size`                                                                                                                                                                                                                      | *Optional[int]*                                                                                                                                                                                                             | :heavy_minus_sign:                                                                                                                                                                                                          | Number of documents to return. The maximum number of documents is 1000; zero requires at least one facet.                                                                                                                                            |
| `consistent_read` | *Optional[bool]* | :heavy_minus_sign: | Overlay eligible inherited and own pending writes on the selected Branch's committed snapshot; ordinary Branch reads use only the snapshot. Allowed on a directly selected Branch or an Alias that currently targets a Branch; the server resolves the Alias. Tag refs and an Alias that targets a Tag already include their fixed inherited writes but reject true with 400; pending bulk imports are excluded until a background build materializes them, and a large pending payload can return 429. |
| `include_vectors`                                                                                                                                                                                                           | *Optional[bool]*                                                                                                                                                                                                            | :heavy_minus_sign:                                                                                                                                                                                                          | If your application need to include vector values in the response, set includeVectors to true.                                                                                                                              |
| `sort`                                                                                                                                                                                                                      | List[Dict[str, *Any*]]                                                                                                                                                                                                      | :heavy_minus_sign:                                                                                                                                                                                                          | List of field name, sort direction pairs.                                                                                                                                                                                   |
| `fields`                                                                                                                                                                                                                    | [Optional[models.FieldsSelectorUnion]](../../models/fieldsselectorunion.md)                                                                                                                                                 | :heavy_minus_sign:                                                                                                                                                                                                          | An object to specify a list of field names to include and/or exclude in the result.                                                                                                                                         |
| `partition_filter`                                                                                                                                                                                                          | [Optional[models.PartitionFilter]](../../models/partitionfilter.md)                                                                                                                                                         | :heavy_minus_sign:                                                                                                                                                                                                          | N/A                                                                                                                                                                                                                         |
| `retries`                                                                                                                                                                                                                   | [Optional[utils.RetryConfig]](../../models/utils/retryconfig.md)                                                                                                                                                            | :heavy_minus_sign:                                                                                                                                                                                                          | Configuration to override the default retry behavior of the client.                                                                                                                                                         |

### Response

**[models.QueryCollectionResponse](../../models/querycollectionresponse.md)** — Use `res.results` for full result items (with `.score`, etc.); use `res.documents` for document bodies only. When `is_docs_inline` is false, the SDK auto-fetches from `docs_url` so results are always populated.

### Errors

| Error Type                   | Status Code                  | Content Type                 |
| ---------------------------- | ---------------------------- | ---------------------------- |
| errors.BadRequestError       | 400                          | application/json             |
| errors.UnauthenticatedError  | 401                          | application/json             |
| errors.ResourceNotFoundError | 404                          | application/json             |
| errors.TooManyRequestsError  | 429                          | application/json             |
| errors.InternalServerError   | 500                          | application/json             |
| errors.APIError              | 4XX, 5XX                     | \*/\*                        |

### Native reranking

All sync/async query methods accept optional `rerank` as
`models.RerankConfig` or `models.RerankConfigTypedDict`. Omitted/null preserves
existing search behavior. See [native reranking](../../native-reranking.md)
for default/custom examples, candidate limits and status-aware score handling.

See [Bayesian search and native embeddings](../../bayesian-native-embeddings.md) for the pinned contract and examples.
