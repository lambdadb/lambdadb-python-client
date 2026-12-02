# IndexConfigsObject


## Fields

| Field                                        | Type                                         | Required                                     | Description                                  |
| -------------------------------------------- | -------------------------------------------- | -------------------------------------------- | -------------------------------------------- |
| `type`                                       | [models.TypeObject](../models/typeobject.md) | :heavy_check_mark:                           | N/A                                          |
| `object_index_configs`                       | Dict[str, *Any*]                             | :heavy_check_mark:                           | Nested field configurations, keyed by field name; may be empty. Each child takes the settings of its own type, as a top-level field does, including the optional `description`, and is sent unchanged. The server validates each child by the rules of its type at every depth and returns HTTP 400 for `analyzers` on a vector or object child and for `objectIndexConfigs` on a vector child. |
| `description`                                | *Optional[str]*                              | :heavy_minus_sign:                           | Optional free-form explanation of what the field holds, up to 255 characters. Returned in collection reads only when set and never affects indexing. On update, omitting it or `None` keeps the stored description, `""` clears it, and any other value replaces it without reindexing. Not accepted on the server-managed `id` field. |