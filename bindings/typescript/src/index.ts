import { Ajv2020, type ErrorObject, type ValidateFunction } from "ajv/dist/2020.js";
import { schema } from "./schema.js";
import type { BetulaTypes } from "./types.js";

export type * from "./types.js";

export type Kind = keyof BetulaTypes;

export class BetulaValidationError extends Error {
  constructor(
    readonly kind: Kind,
    readonly errors: ErrorObject[],
  ) {
    super(`invalid ${kind}: ${ajv.errorsText(errors)}`);
    this.name = "BetulaValidationError";
  }
}

const ajv = new Ajv2020({ strict: true, allowUnionTypes: true, allErrors: true });
ajv.addSchema(schema as object);
const validators = new Map<Kind, ValidateFunction>();

function validatorFor(kind: Kind): ValidateFunction {
  let validate = validators.get(kind);
  if (!validate) {
    if (!Object.hasOwn(schema.$defs, kind)) throw new Error(`unknown betula kind: ${String(kind)}`);
    validate = ajv.compile({ $ref: `${schema.$id}#/$defs/${kind}` });
    validators.set(kind, validate);
  }
  return validate;
}

/**
 * `start <= end` on Annotation (also in an AnnotationCollection) and Location, which JSON Schema can't express.
 * Runs after the schema check, so `data` is already known to be well-formed.
 */
function intervalErrors(kind: Kind, data: unknown, path = ""): ErrorObject[] {
  if (kind === "AnnotationCollection") {
    const { features } = data as { features: unknown[] };
    return features.flatMap((feature, i) => intervalErrors("Annotation", feature, `${path}/features/${i}`));
  }
  if (kind !== "Annotation" && kind !== "Location") return [];
  const node = data as { start: number; end: number; children?: unknown[] };
  const errors: ErrorObject[] = [];
  if (node.start > node.end) {
    errors.push({
      instancePath: `${path}/end`,
      schemaPath: "#/interval_order",
      keyword: "intervalOrder",
      params: { start: node.start, end: node.end },
      message: `start (${node.start}) must be <= end (${node.end}); intervals are 1-based inclusive`,
    });
  }
  node.children?.forEach((child, i) => errors.push(...intervalErrors(kind, child, `${path}/children/${i}`)));
  return errors;
}

/** The HSP fields that record the strand, per BLAST program, as in BLAST's XML2 output. */
const strandFields = new Map<string, readonly ("queryStrand" | "hitStrand" | "queryFrame" | "hitFrame")[]>([
  ["blastn", ["queryStrand", "hitStrand"]],
  ["blastx", ["queryFrame"]],
  ["tblastn", ["hitFrame"]],
  ["tblastx", ["queryFrame", "hitFrame"]],
]);

/** BlastResult HSPs must have the strand or (non-zero) frame fields their program requires. */
function strandErrors(kind: Kind, data: unknown): ErrorObject[] {
  if (kind !== "BlastResult") return [];
  const { program, hits = [] } = data as BetulaTypes["BlastResult"];
  const errors: ErrorObject[] = [];
  hits.forEach((hit, i) =>
    hit.hsps.forEach((hsp, j) => {
      for (const field of strandFields.get(program) ?? []) {
        if (hsp[field]) continue;
        errors.push({
          instancePath: `/hits/${i}/hsps/${j}`,
          schemaPath: "#/strand_required",
          keyword: "strandRequired",
          params: { program, field },
          message: `${program} requires ${field}, and a frame can't be 0`,
        });
      }
    }),
  );
  return errors;
}

/** The rules JSON Schema can't express. `data` must already have passed the schema. */
function ruleErrors(kind: Kind, data: unknown): ErrorObject[] {
  return [...intervalErrors(kind, data), ...strandErrors(kind, data)];
}

/** Type guard: true if `data` conforms to the `kind` schema. */
export function is<K extends Kind>(kind: K, data: unknown): data is BetulaTypes[K] {
  return validatorFor(kind)(data) && ruleErrors(kind, data).length === 0;
}

/** Validate already-decoded JSON, throwing `BetulaValidationError` if it doesn't conform. */
export function parse<K extends Kind>(kind: K, data: unknown): BetulaTypes[K] {
  const validate = validatorFor(kind);
  if (!validate(data)) throw new BetulaValidationError(kind, validate.errors ?? []);
  const errors = ruleErrors(kind, data);
  if (errors.length > 0) throw new BetulaValidationError(kind, errors);
  return data as BetulaTypes[K];
}

/** Parse JSON text, throwing `BetulaValidationError` if it doesn't conform. */
export function parseJson<K extends Kind>(kind: K, text: string): BetulaTypes[K] {
  return parse(kind, JSON.parse(text));
}
