(conventions)=
# Conventions

Where a community format is well specified, betula follows it. Where it isn't, betula decides and
documents the decision here.

## Coordinates

Intervals are **1-based and inclusive**, following GFF3 (columns 4 and 5): a feature covering the
first ten bases of a sequence has `start: 1` and `end: 10`, and its length is `end - start + 1`.
This applies to `annotation` and to the `location` primitive.

### Differences from other formats

| Format | Convention | Convert to betula |
|---|---|---|
| GFF3, GTF, VCF | 1-based, inclusive | `start`, `end` unchanged |
| BED | 0-based, half-open | `start + 1`, `end` unchanged |
| Python / Rust ranges, slicing | 0-based, half-open | `start + 1`, `end` unchanged |

Converting from betula to BED or to a slice is the reverse: `start - 1`, `end` unchanged. The usual
mistake is forgetting the shift on `start` only, which silently moves every feature one base.

### Zero-length intervals

betula does not represent zero-length intervals (a point between two bases, such as an insertion
site or a cut site): every interval covers at least one base. GFF3 writes such a site as
`start` equal to `end`, meaning the point to the right of that base. betula reads the same numbers
as a one-base feature, so copying them changes their meaning. None of the current consumers need
zero-length intervals; supporting them would be a schema change.

## BLAST coordinates

`blast-result` copies coordinates and frames from BLAST's XML output (`-outfmt 5`) for every program
(blastn, blastp, blastx, tblastn, tblastx). They are 1-based and inclusive, in nucleotides for a
nucleotide sequence (also when translated) and amino acids for a protein. The `start <= end` rule
does not apply. Checked against BLAST+ 2.16.0:

| Program | Minus strand |
|---|---|
| blastn | `hitFrom > hitTo`, and `hitFrame: -1` |
| blastx, tblastx (query) | `queryFrom <= queryTo`; `queryFrame` is negative |
| tblastn, tblastx (subject) | `hitFrom <= hitTo`; `hitFrame` is negative |
| blastp | no strand; both frames are 0 |

Both frames are required: for translated searches they are the only record of the strand. Tabular output (`-outfmt 6`) differs: it swaps from and to on the minus strand for
translated searches too. When converting from it, sort each translated pair and keep the frames (request the
`qframe` and `sframe` columns); its frames for blastp are 1, so write 0.

## Absent values

No betula schema allows `null`. Leave an optional field out instead.

## Extra data

Unknown fields are rejected. Put application-specific data in the optional `metadata` field, whose
values are strings or lists of strings:

- `sequence`, `distance-matrix`, `blast-result`: on the top-level object.
- `alignment`: on the wrapped form. A bare array has nowhere to put it, so wrap it.
- `tree`: on every node.
- `annotation`: use `attributes` (GFF3 column 9), on every node.

Keys that turn out to be common can become fields of the schema.

(conformance)=
## Conformance

A document conforms to betula if it passes its JSON Schema **and** the rules below, which JSON
Schema can't express. The bindings check both. If you validate with the schema alone, in any
language, you must also implement the rules.

| Schemas | Rule |
|---|---|
| `annotation` (every node, including `children`), `core/location` | `start <= end` |

To test an implementation, run the fixtures in `examples/<name>/`:

| Directory | Schema alone | Conforming implementation |
|---|---|---|
| `valid` | accepts | accepts |
| `invalid` | rejects | rejects |
| `invalid-rules` | accepts | rejects |
