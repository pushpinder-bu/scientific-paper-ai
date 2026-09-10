"""Reusable, query-oriented experimental metadata schema."""

NULLABLE_STRING = {"type": ["string", "null"]}
STRING_ARRAY = {"type": "array", "items": {"type": "string"}}


def labeled_entity(extra=None, required=None):
    properties = {
        "raw_label": NULLABLE_STRING,
        "raw_labels": STRING_ARRAY,
        "normalized_labels": STRING_ARRAY,
        "source_evidence": STRING_ARRAY,
        "uncertainty": NULLABLE_STRING,
    }
    properties.update(extra or {})
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": ["raw_label", "raw_labels", "normalized_labels", "source_evidence", "uncertainty"] + (required or []),
    }


EXPERIMENTAL_CONTEXT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "schema_version": {"type": "string"},
        "species": {"type": "array", "items": labeled_entity({
            "name": NULLABLE_STRING, "strain": NULLABLE_STRING,
            "sex": NULLABLE_STRING, "age": NULLABLE_STRING,
        }, ["name", "strain", "sex", "age"])},
        "cell_types": {"type": "array", "items": labeled_entity({
            "name": NULLABLE_STRING, "parent_tissue": NULLABLE_STRING,
        }, ["name", "parent_tissue"])},
        "tissues": {"type": "array", "items": labeled_entity()},
        "experimental_models": {"type": "array", "items": labeled_entity({
            "model_id": {"type": "string"}, "name": NULLABLE_STRING,
            "model_type": NULLABLE_STRING, "species": NULLABLE_STRING,
            "cell_type": NULLABLE_STRING, "tissue": NULLABLE_STRING,
            "description": NULLABLE_STRING,
        }, ["model_id", "name", "model_type", "species", "cell_type", "tissue", "description"])},
        "protocols": {"type": "array", "items": labeled_entity({
            "protocol_id": {"type": "string"}, "name": NULLABLE_STRING,
            "category": NULLABLE_STRING, "description": NULLABLE_STRING,
            "associated_models": STRING_ARRAY, "associated_assays": STRING_ARRAY,
        }, ["protocol_id", "name", "category", "description", "associated_models", "associated_assays"])},
        "experimental_factors": {"type": "array", "items": labeled_entity({
            "factor_id": {"type": "string"}, "factor": NULLABLE_STRING,
            "factor_type": NULLABLE_STRING, "groups": STRING_ARRAY,
            "reference_group": NULLABLE_STRING, "comparison_groups": STRING_ARRAY,
        }, ["factor_id", "factor", "factor_type", "groups", "reference_group", "comparison_groups"])},
        "perturbations": {"type": "array", "items": labeled_entity({
            "name": NULLABLE_STRING, "type": NULLABLE_STRING, "target": NULLABLE_STRING,
            "dose": NULLABLE_STRING, "duration": NULLABLE_STRING,
            "associated_factor_id": NULLABLE_STRING,
        }, ["name", "type", "target", "dose", "duration", "associated_factor_id"])},
        "controls": {"type": "array", "items": labeled_entity({
            "name": NULLABLE_STRING, "control_type": NULLABLE_STRING,
            "paired_with": NULLABLE_STRING,
        }, ["name", "control_type", "paired_with"])},
        "timepoints": {"type": "array", "items": labeled_entity({
            "label": NULLABLE_STRING, "value": NULLABLE_STRING,
            "unit": NULLABLE_STRING, "context": NULLABLE_STRING,
        }, ["label", "value", "unit", "context"])},
        "assays": {"type": "array", "items": labeled_entity({
            "assay_id": {"type": "string"}, "name": NULLABLE_STRING,
            "modality": NULLABLE_STRING, "purpose": NULLABLE_STRING,
            "associated_factor_ids": STRING_ARRAY, "associated_models": STRING_ARRAY,
        }, ["assay_id", "name", "modality", "purpose", "associated_factor_ids", "associated_models"])},
        "replicate_structure": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "properties": {
                "experiment_id": {"type": "string"},
                "biological_replicates": {"type": ["integer", "null"]},
                "technical_replicates": {"type": ["integer", "null"]},
                "unit_of_inference": NULLABLE_STRING,
                "clarity": {"type": "string", "enum": ["clear", "partial", "unclear"]},
                "source_evidence": STRING_ARRAY, "uncertainty": NULLABLE_STRING,
            },
            "required": ["experiment_id", "biological_replicates", "technical_replicates", "unit_of_inference", "clarity", "source_evidence", "uncertainty"],
        }},
    },
    "required": ["schema_version", "species", "cell_types", "tissues", "experimental_models", "protocols", "experimental_factors", "perturbations", "controls", "timepoints", "assays", "replicate_structure"],
}
