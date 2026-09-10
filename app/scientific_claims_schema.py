"""Strict structured-output schema for scientific claim extraction."""

from copy import deepcopy
from .experimental_contrast import EXPERIMENTAL_CONTRAST_SCHEMA


SUPPORTING_EVIDENCE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "source": {"type": "string"},
        "evidence_type": {"type": "string"},
        "experiment": {"type": "string"},
        "result": {"type": "string"},
        "supports_claim": {
            "type": "string",
            "enum": ["strongly", "partially", "weakly", "contradicts"],
        },
    },
    "required": [
        "source",
        "evidence_type",
        "experiment",
        "result",
        "supports_claim",
    ],
}


SCIENTIFIC_CLAIMS_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "paper_id": {"type": "string"},
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "claim_id": {
                        "type": "string",
                        "pattern": "^C[0-9]{3}$",
                    },
                    "claim": {"type": "string"},
                    "claim_type": {
                        "type": "string",
                        "enum": [
                            "biological",
                            "mechanistic",
                            "clinical",
                            "computational",
                            "methodological",
                            "descriptive",
                        ],
                    },
                    "claim_scope": {
                        "type": "string",
                        "enum": [
                            "gene",
                            "pathway",
                            "cell_state",
                            "cell_type",
                            "mechanism",
                            "phenotype",
                            "treatment_response",
                            "clinical_outcome",
                            "model_performance",
                            "other",
                        ],
                    },
                    "claim_importance": {
                        "type": "string",
                        "enum": ["central", "major", "supporting"],
                    },
                    "authors_claim_strength": {
                        "type": "string",
                        "enum": ["strong", "moderate", "cautious"],
                    },
                    "evidence_strength": {
                        "type": "string",
                        "enum": ["strong", "moderate", "weak", "insufficient"],
                    },
                    "supporting_evidence": {
                        "type": "array",
                        "items": SUPPORTING_EVIDENCE_SCHEMA,
                    },
                    "models": {"type": "array", "items": {"type": "string"}},
                    "conditions": {"type": "array", "items": {"type": "string"}},
                    "omics_modality": {
                        "type": "string",
                        "enum": [
                            "none",
                            "bulk_rna",
                            "scrna",
                            "snrna",
                            "spatial",
                            "atac",
                            "multiomics",
                            "proteomics",
                            "metabolomics",
                            "other",
                        ],
                    },
                    "alternative_interpretations": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "missing_evidence": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "within_paper_contradictions": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "external_validation": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "status": {
                                "type": "string",
                                "enum": ["full", "partial", "none", "unclear"],
                            },
                            "testable_components": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "untestable_components": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                            "required_data": {
                                "type": "array",
                                "items": {"type": "string"},
                            },
                        },
                        "required": [
                            "status",
                            "testable_components",
                            "untestable_components",
                            "required_data",
                        ],
                    },
                    "public_data": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "repository": {"type": "string"},
                            "accession": {"type": "string"},
                        },
                        "required": ["repository", "accession"],
                    },
                },
                "required": [
                    "claim_id",
                    "claim",
                    "claim_type",
                    "claim_scope",
                    "claim_importance",
                    "authors_claim_strength",
                    "evidence_strength",
                    "supporting_evidence",
                    "models",
                    "conditions",
                    "omics_modality",
                    "alternative_interpretations",
                    "missing_evidence",
                    "within_paper_contradictions",
                    "external_validation",
                    "public_data",
                ],
            },
        },
    },
    "required": ["paper_id", "claims"],
}

# The model-generation contract remains stable; contrast decomposition is a
# deterministic post-processing layer grounded in experiment records.
SCIENTIFIC_CLAIMS_GENERATION_SCHEMA = deepcopy(SCIENTIFIC_CLAIMS_SCHEMA)
SCIENTIFIC_CLAIMS_SCHEMA["properties"]["schema_version"]={"type":"string"}
SCIENTIFIC_CLAIMS_SCHEMA["properties"]["experimental_contrasts"]={"type":"array","items":EXPERIMENTAL_CONTRAST_SCHEMA}
SCIENTIFIC_CLAIMS_SCHEMA["properties"]["claims"]["items"]["properties"]["experimental_contrasts"]={"type":"array","items":EXPERIMENTAL_CONTRAST_SCHEMA}
SCIENTIFIC_CLAIMS_SCHEMA["properties"]["claims"]["items"]["required"].append("experimental_contrasts")
SCIENTIFIC_CLAIMS_SCHEMA["required"].extend(["schema_version","experimental_contrasts"])
