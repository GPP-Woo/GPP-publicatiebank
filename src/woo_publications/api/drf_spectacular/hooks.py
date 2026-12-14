from typing import Required, TypedDict

from django.http import HttpRequest

from drf_spectacular.generators import SchemaGenerator
from glom import Iter, T, glom


class Tag(TypedDict, total=False):
    name: Required[str]
    description: str


class Operation(TypedDict, total=False):
    tags: list[str]


class Schema(TypedDict, total=False):
    paths: dict[str, dict[str, Operation]]
    tags: list[Tag]


def automatic_tag_inclusion(
    result: Schema,
    generator: SchemaGenerator,
    request: HttpRequest | None,
    public: bool,
) -> Schema:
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
