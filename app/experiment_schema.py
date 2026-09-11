"""Loss-minimized, query-oriented experiment record schema."""

NULLABLE_STRING = {"type": ["string", "null"]}
STRING_ARRAY = {"type": "array", "items": {"type": "string"}}

LABELED_VALUE_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {"raw_label": NULLABLE_STRING, "raw_labels": STRING_ARRAY, "normalized_labels": STRING_ARRAY},
    "required": ["raw_label", "raw_labels", "normalized_labels"],
}

EXPERIMENT_FACTOR_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "factor": LABELED_VALUE_SCHEMA, "factor_type": NULLABLE_STRING,
        "groups": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "reference_group": LABELED_VALUE_SCHEMA, "comparisons": STRING_ARRAY,
    },
    "required": ["factor", "factor_type", "groups", "reference_group", "comparisons"],
}

EXPERIMENT_PERTURBATION_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "name": LABELED_VALUE_SCHEMA, "target": NULLABLE_STRING, "type": NULLABLE_STRING,
        "dose": NULLABLE_STRING, "duration": NULLABLE_STRING,
        "start_time": NULLABLE_STRING, "end_time": NULLABLE_STRING,
    },
    "required": ["name", "target", "type", "dose", "duration", "start_time", "end_time"],
}

EXPERIMENT_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "experiment_id": {"type": "string"}, "name": {"type": "string"},
        "scientific_purpose": {"type": "string"}, "associated_claim_ids": STRING_ARRAY,
        "species": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "tissues": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "cell_types": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "experimental_model": LABELED_VALUE_SCHEMA,
        "biological_model_or_system": LABELED_VALUE_SCHEMA,
        "experimental_platform_or_construct": LABELED_VALUE_SCHEMA,
        "protocols": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "experimental_factors": {"type": "array", "items": EXPERIMENT_FACTOR_SCHEMA},
        "perturbations": {"type": "array", "items": EXPERIMENT_PERTURBATION_SCHEMA},
        "controls": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "timepoints": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "assays": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "readouts": {"type": "array", "items": LABELED_VALUE_SCHEMA},
        "biological_replicates": {"type": ["integer", "null"]},
        "technical_replicates": {"type": ["integer", "null"]},
        "unit_of_inference": NULLABLE_STRING,
        # Distinct from biological_replicates/technical_replicates (replicate
        # STRUCTURE -- how many independent repeats of the experiment were
        # run). This instead captures a literal count the paper reports for
        # what was actually sequenced/profiled/collected in this experiment
        # -- e.g. "9,604 cells per genotype retained after QC", "4 sequencing
        # libraries", "n=12 mice". A real gap this closes: "how many samples
        # were sequenced?" was unanswerable even when the paper stated an
        # exact figure, because no schema field existed to hold it.
        "sample_size_or_sequencing_depth": NULLABLE_STRING,
        "figure_panels": STRING_ARRAY,
        "statistics": STRING_ARRAY,
        "public_resources": {
            "type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "properties": {"repository": {"type": "string"}, "identifier": {"type": "string"}, "role": {"type": "string"}},
                "required": ["repository", "identifier", "role"],
            },
        },
        "source_evidence": STRING_ARRAY, "uncertainties": STRING_ARRAY,
    },
    "required": [
        "experiment_id", "name", "scientific_purpose", "associated_claim_ids", "species",
        "tissues", "cell_types", "experimental_model", "biological_model_or_system",
        "experimental_platform_or_construct", "protocols", "experimental_factors",
        "perturbations", "controls", "timepoints", "assays", "readouts",
        "biological_replicates", "technical_replicates", "unit_of_inference",
        "sample_size_or_sequencing_depth",
        "figure_panels", "statistics", "public_resources", "source_evidence", "uncertainties",
    ],
}

EXPERIMENTS_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {
        "schema_version": {"type": "string"}, "paper_id": {"type": "string"},
        "experiments": {"type": "array", "items": EXPERIMENT_SCHEMA},
    },
    "required": ["schema_version", "paper_id", "experiments"],
}
