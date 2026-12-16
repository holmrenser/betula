"""Pydantic bindings for the betula schemas.

`betula_schema.models` is generated from the JSON Schemas; don't edit it by hand.

Parse with `parse_json` / `parse` rather than calling `model_validate*`
directly: they validate in Pydantic's strict mode, which is what makes these
models agree with the JSON Schema. Lax mode would coerce, e.g., the string
"1" into an int where the schema requires a JSON integer. They also reject
explicit nulls and enforce the rules JSON Schema can't express. Write with
`dump_json` rather than `model_dump_json`, which writes absent fields as null.
"""

from typing import Any, LiteralString, TypeVar

from pydantic import BaseModel, RootModel, ValidationError
from pydantic_core import InitErrorDetails, PydanticCustomError

from betula_schema.models import (
    Alignment,
    Annotation,
    AnnotationCollection,
    BlastParameters,
    BlastResult,
    BlastStatistics,
    DistanceMatrix,
    DnaAlphabet,
    DnaSequence,
    Hit,
    HitMember,
    Hsp,
    Identifier,
    Location,
    Metadata,
    ProteinAlphabet,
    ProteinSequence,
    RnaAlphabet,
    RnaSequence,
    Sequence,
    SequenceReference,
    TaxonomyNode,
    Tree,
    UntypedSequence,
    UnwrappedAlignment,
    WrappedAlignment,
)

__version__ = "0.7.0"

M = TypeVar("M", bound=BaseModel)

# The HSP fields that record the strand, per BLAST program, as in BLAST's XML2 output.
_STRAND_FIELDS: dict[str, tuple[str, ...]] = {
    "blastn": ("queryStrand", "hitStrand"),
    "blastx": ("queryFrame",),
    "tblastn": ("hitFrame",),
    "tblastx": ("queryFrame", "hitFrame"),
}


def _check(model: M) -> M:
    """Enforce what the generated models don't, raising the same `ValidationError` they do.

    - No explicit nulls: no betula schema allows `null`, but an optional field is
      generated as `X | None`, which accepts it.
    - `start <= end` on Annotation (also in an AnnotationCollection) and Location, which JSON Schema can't
      express.
    - BlastResult HSPs have the strand or (non-zero) frame fields their program requires.
    """
    errors: list[InitErrorDetails] = []

    def add(loc: tuple[str | int, ...], value: Any, kind: LiteralString, message: LiteralString) -> None:
        errors.append(InitErrorDetails(type=PydanticCustomError(kind, message), loc=loc, input=value))

    def walk(node: Any, loc: tuple[str | int, ...]) -> None:
        if isinstance(node, list):
            for i, item in enumerate(node):
                walk(item, (*loc, i))
        elif isinstance(node, RootModel):
            walk(node.root, loc)
        elif isinstance(node, BaseModel):
            for name, field in type(node).model_fields.items():
                value = getattr(node, name)
                field_loc = (*loc, field.alias or name)
                if value is not None:
                    walk(value, field_loc)
                elif name in node.model_fields_set:
                    add(field_loc, value, "null_not_allowed", "null is not allowed; omit the field instead")
            if isinstance(node, (Annotation, Location)) and node.start > node.end:
                add(
                    (*loc, "end"),
                    node.end,
                    "interval_order",
                    "end must be >= start; intervals are 1-based inclusive",
                )
            if isinstance(node, BlastResult):
                for i, hit in enumerate(node.hits or []):
                    for j, hsp in enumerate(hit.hsps):
                        for name in _STRAND_FIELDS.get(node.program, ()):
                            if not getattr(hsp, name):
                                add(
                                    (*loc, "hits", i, "hsps", j, name),
                                    getattr(hsp, name),
                                    "strand_required",
                                    "the program requires this strand or frame field, and a frame can't be 0",
                                )

    walk(model, ())
    if errors:
        raise ValidationError.from_exception_data(type(model).__name__, errors)
    return model


def parse_json(model: type[M], data: str | bytes) -> M:
    """Parse JSON text into `model`, raising `ValidationError` if it doesn't conform.

    >>> tree = parse_json(Tree, '{"name": "A", "length": 0.1, "children": []}')
    >>> tree.name
    'A'
    >>> parse_json(Tree, '{"name": "A", "length": "x", "children": []}')  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ValidationError: 1 validation error for Tree
    """
    return _check(model.model_validate_json(data, strict=True))


def parse(model: type[M], data: Any) -> M:
    """Validate already-decoded JSON (dicts/lists/scalars) into `model`.

    Strict, like the schema: a numeric string is not coerced to a number.

    >>> parse(Tree, {"name": "A", "length": 0.1, "children": []}).length
    0.1
    >>> parse(Tree, {"name": "A", "length": "0.1", "children": []})  # doctest: +IGNORE_EXCEPTION_DETAIL
    Traceback (most recent call last):
    ValidationError: 1 validation error for Tree
    """
    return _check(model.model_validate(data, strict=True))


def dump_json(model: BaseModel) -> str:
    """Serialize `model` to JSON text, omitting absent optional fields.

    Plain `model_dump_json()` writes them as `null`, which no betula schema allows.

    >>> dump_json(parse_json(Tree, '{"name": "A", "length": 0.1, "children": []}'))
    '{"name":"A","length":0.1,"children":[]}'
    """
    return model.model_dump_json(exclude_none=True, by_alias=True)


__all__ = [
    "Alignment",
    "Annotation",
    "AnnotationCollection",
    "BlastParameters",
    "BlastResult",
    "BlastStatistics",
    "DistanceMatrix",
    "DnaAlphabet",
    "DnaSequence",
    "Hit",
    "HitMember",
    "Hsp",
    "Identifier",
    "Location",
    "Metadata",
    "ProteinAlphabet",
    "ProteinSequence",
    "RnaAlphabet",
    "RnaSequence",
    "Sequence",
    "SequenceReference",
    "TaxonomyNode",
    "Tree",
    "UntypedSequence",
    "UnwrappedAlignment",
    "ValidationError",
    "WrappedAlignment",
    "dump_json",
    "parse",
    "parse_json",
]
