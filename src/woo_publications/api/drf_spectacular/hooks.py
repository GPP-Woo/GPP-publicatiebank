from typing import Any

from django.http import HttpRequest

from drf_spectacular.generators import SchemaGenerator
from glom import Iter, T, glom


def automatic_tag_inclusion(
    result: dict[str, Any],
    generator: SchemaGenerator,
    request: HttpRequest | None,
    public: bool,
) -> dict[str, Any]:
    result["tags"] = glom(
        result,
        (
            # get all tags in the following format: '[[["foo"], [["bar"]]]'
            "paths.*.*.tags",
            (
                # flattens the lists and returns only the unique values as such:
                # [{"name": "foo"}, {"name": "bar"}]
                Iter().flatten().flatten().unique(),
                [{"name": T}],
            ),
        ),
    )

    return result
