# app/paper_evidence_schema.py

import copy

from .experimental_context_schema import EXPERIMENTAL_CONTEXT_SCHEMA
from .experiment_schema import EXPERIMENT_SCHEMA


PAPER_EVIDENCE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {

        # ====================================================
        # PAPER IDENTITY
        # ====================================================

        "paper_metadata": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "title": {
                    "type": "string"
                },
                "authors": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },
                "journal": {
                    "type": "string"
                },
                "year": {
                    "type": "string"
                },
                "doi": {
                    "type": "string"
                },
                "paper_type": {
                    "type": "string",
                    "enum": [
                        "basic_science",
                        "clinical_trial",
                        "bioinformatics",
                        "methods",
                        "review",
                        "observational",
                        "other"
                    ]
                }
            },
            "required": [
                "title",
                "authors",
                "journal",
                "year",
                "doi",
                "paper_type"
            ]
        },

        # ====================================================
        # QUICK-READ CORE
        # ====================================================

        "quick_read": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "one_sentence_conclusion": {
                    "type": "string"
                },

                "executive_summary": {
                    "type": "string"
                },

                "why_it_matters": {
                    "type": "string"
                },

                "overall_confidence": {
                    "type": "string",
                    "enum": [
                        "high",
                        "moderate",
                        "low"
                    ]
                },

                "main_caveat": {
                    "type": "string"
                }
            },
            "required": [
                "one_sentence_conclusion",
                "executive_summary",
                "why_it_matters",
                "overall_confidence",
                "main_caveat"
            ]
        },

        # ====================================================
        # SCIENTIFIC QUESTION
        # ====================================================

        "scientific_objective": {
            "type": "string"
        },

        "hypothesis": {
            "type": "string"
        },

        "background_rationale": {
            "type": "string"
        },

        # ====================================================
        # STUDY DESIGN
        # ====================================================

        "study_models": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "model": {
                        "type": "string"
                    },

                    "species_or_population": {
                        "type": "string"
                    },

                    "role": {
                        "type": "string"
                    }
                },
                "required": [
                    "model",
                    "species_or_population",
                    "role"
                ]
            }
        },

        "experimental_design": {
            "type": "array",
            "items": {
                "type": "string"
            }
        },

        "controls": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "control": {
                        "type": "string"
                    },

                    "purpose": {
                        "type": "string"
                    },

                    "where_used": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    }
                },
                "required": [
                    "control",
                    "purpose",
                    "where_used"
                ]
            }
        },

        # Optional for backward compatibility with historical evidence files.
        "experimental_context": EXPERIMENTAL_CONTEXT_SCHEMA,
        "experiments": {
            "type": "array",
            "items": EXPERIMENT_SCHEMA,
        },

        # ====================================================
        # WORKFLOW
        # ====================================================

        "workflow_steps": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "step": {
                        "type": "integer"
                    },

                    "label": {
                        "type": "string"
                    },

                    "description": {
                        "type": "string"
                    }
                },
                "required": [
                    "step",
                    "label",
                    "description"
                ]
            }
        },

        # ====================================================
        # METHODS
        # ====================================================

        "methods": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "category": {
                        "type": "string"
                    },

                    "method": {
                        "type": "string"
                    },

                    "purpose": {
                        "type": "string"
                    }
                },
                "required": [
                    "category",
                    "method",
                    "purpose"
                ]
            }
        },

        # ====================================================
        # MAJOR FINDINGS
        # ====================================================

        "major_findings": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "finding_id": {
                        "type": "string"
                    },

                    "finding": {
                        "type": "string"
                    },

                    "biological_interpretation": {
                        "type": "string"
                    },

                    "quantitative_summary": {
                        "type": "string"
                    },

                    "supporting_figures": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "supporting_text_sections": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "confidence": {
                        "type": "string",
                        "enum": [
                            "high",
                            "moderate",
                            "low"
                        ]
                    },
                    "structured_subfindings": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "subfinding_id": {"type": "string"},
                                "finding": {"type": "string"},
                                "figure_panels": {"type": "array", "items": {"type": "string"}},
                                "source_evidence": {"type": "array", "items": {"type": "string"}}
                            },
                            "required": ["subfinding_id", "finding", "figure_panels", "source_evidence"]
                        }
                    }
                },
                "required": [
                    "finding_id",
                    "finding",
                    "biological_interpretation",
                    "quantitative_summary",
                    "supporting_figures",
                    "supporting_text_sections",
                    "confidence"
                ]
            }
        },

        # ====================================================
        # FIGURES
        # ====================================================

        "figures": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "figure": {
                        "type": "string"
                    },

                    "purpose": {
                        "type": "string"
                    },

                    "key_panels": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {

                                "panel": {
                                    "type": "string"
                                },

                                "finding": {
                                    "type": "string"
                                },

                                "why_important": {
                                    "type": "string"
                                }
                            },
                            "required": [
                                "panel",
                                "finding",
                                "why_important"
                            ]
                        }
                    },

                    "controls": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "visual_findings": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "quantitative_findings": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "interpretation": {
                        "type": "string"
                    },

                    "caveats": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    }
                },
                "required": [
                    "figure",
                    "purpose",
                    "key_panels",
                    "controls",
                    "visual_findings",
                    "quantitative_findings",
                    "interpretation",
                    "caveats"
                ]
            }
        },

        # ====================================================
        # REPLICATES / STATS
        # ====================================================

        "replicates_and_statistics": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "source": {
                        "type": "string"
                    },

                    "experiment": {
                        "type": "string"
                    },

                    "n": {
                        "type": "string"
                    },

                    "replicate_type": {
                        "type": "string"
                    },

                    "statistical_test": {
                        "type": "string"
                    },

                    "error_bars": {
                        "type": "string"
                    },

                    "important_comparisons": {
                        "type": "string"
                    },

                    "assessment": {
                        "type": "string"
                    }
                },
                "required": [
                    "source",
                    "experiment",
                    "n",
                    "replicate_type",
                    "statistical_test",
                    "error_bars",
                    "important_comparisons",
                    "assessment"
                ]
            }
        },

        # ====================================================
        # UNIVERSAL REPRODUCIBILITY ASSESSMENT
        # ====================================================

        "reproducibility": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "overall_rating": {
                    "type": "string",
                    "enum": [
                        "excellent",
                        "good",
                        "moderate",
                        "limited",
                        "poor"
                    ]
                },

                "summary": {
                    "type": "string"
                },

                "well_documented": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "available_by_reference": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "missing_or_unclear": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "data_availability": {
                    "type": "string"
                },

                "code_availability": {
                    "type": "string"
                },

                "protocol_availability": {
                    "type": "string"
                },

                "software_and_versions": {
                    "type": "string"
                },

                "replicate_clarity": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {

                        "assessment": {
                            "type": "string",
                            "enum": [
                                "clear",
                                "partially_clear",
                                "unclear"
                            ]
                        },

                        "details": {
                            "type": "string"
                        }
                    },
                    "required": [
                        "assessment",
                        "details"
                    ]
                },

                "statistics_reproducibility": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {

                        "assessment": {
                            "type": "string",
                            "enum": [
                                "sufficient",
                                "partially_sufficient",
                                "insufficient"
                            ]
                        },

                        "details": {
                            "type": "string"
                        }
                    },
                    "required": [
                        "assessment",
                        "details"
                    ]
                },

                "major_barriers": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "what_would_improve_reproducibility": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                }
            },

            "required": [
                "overall_rating",
                "summary",
                "well_documented",
                "available_by_reference",
                "missing_or_unclear",
                "data_availability",
                "code_availability",
                "protocol_availability",
                "software_and_versions",
                "replicate_clarity",
                "statistics_reproducibility",
                "major_barriers",
                "what_would_improve_reproducibility"
            ]
        },

        # ====================================================
        # LIMITATIONS AND QUESTIONS
        # ====================================================

        "limitations": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "limitation": {
                        "type": "string"
                    },

                    "why_it_matters": {
                        "type": "string"
                    },

                    "severity": {
                        "type": "string",
                        "enum": [
                            "major",
                            "moderate",
                            "minor"
                        ]
                    }
                },
                "required": [
                    "limitation",
                    "why_it_matters",
                    "severity"
                ]
            }
        },

        "open_questions": {
            "type": "array",
            "items": {
                "type": "string"
            }
        },

        "questions_for_authors": {
            "type": "array",
            "items": {
                "type": "string"
            }
        },

        # ====================================================
        # CLAIM → EVIDENCE CHECK
        # ====================================================

        "claim_evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {

                    "claim": {
                        "type": "string"
                    },

                    "evidence": {
                        "type": "array",
                        "items": {
                            "type": "string"
                        }
                    },

                    "assessment": {
                        "type": "string",
                        "enum": [
                            "strongly_supported",
                            "supported",
                            "partially_supported",
                            "weakly_supported",
                            "not_supported"
                        ]
                    },

                    "reasoning": {
                        "type": "string"
                    }
                },
                "required": [
                    "claim",
                    "evidence",
                    "assessment",
                    "reasoning"
                ]
            }
        },

        # ====================================================
        # PAPER CRITIQUE
        # ====================================================

        "paper_critique": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "strengths": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "weaknesses": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "title_assessment": {
                    "type": "string"
                },

                "abstract_assessment": {
                    "type": "string"
                },

                "figures_support_conclusions": {
                    "type": "string"
                },

                "potential_overclaims": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "what_could_be_improved": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                }
            },
            "required": [
                "strengths",
                "weaknesses",
                "title_assessment",
                "abstract_assessment",
                "figures_support_conclusions",
                "potential_overclaims",
                "what_could_be_improved"
            ]
        },

        # ====================================================
        # BASIC SCIENCE-SPECIFIC
        # ====================================================

        "basic_science": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "model_systems": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "perturbations": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "major_assays": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "mechanistic_strength": {
                    "type": "string"
                }
            },
            "required": [
                "model_systems",
                "perturbations",
                "major_assays",
                "mechanistic_strength"
            ]
        },

        # ====================================================
        # CLINICAL-TRIAL-SPECIFIC
        # ====================================================

        "clinical_trial": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "trial_design": {
                    "type": "string"
                },

                "population": {
                    "type": "string"
                },

                "arms": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "randomization": {
                    "type": "string"
                },

                "blinding": {
                    "type": "string"
                },

                "primary_endpoint": {
                    "type": "string"
                },

                "secondary_endpoints": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "effect_size": {
                    "type": "string"
                },

                "adverse_events": {
                    "type": "string"
                },

                "power_and_sample_size": {
                    "type": "string"
                },

                "registration": {
                    "type": "string"
                },

                "clinical_significance": {
                    "type": "string"
                }
            },
            "required": [
                "trial_design",
                "population",
                "arms",
                "randomization",
                "blinding",
                "primary_endpoint",
                "secondary_endpoints",
                "effect_size",
                "adverse_events",
                "power_and_sample_size",
                "registration",
                "clinical_significance"
            ]
        },

        # ====================================================
        # BIOINFORMATICS-SPECIFIC
        # ====================================================

        "bioinformatics": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "computational_question": {
                    "type": "string"
                },

                "datasets": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "algorithm_or_model": {
                    "type": "string"
                },

                "training_validation_test_design": {
                    "type": "string"
                },

                "benchmark_methods": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "performance_metrics": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "external_validation": {
                    "type": "string"
                },

                "risk_of_overfitting": {
                    "type": "string"
                },

                "risk_of_data_leakage": {
                    "type": "string"
                },

                "code_availability": {
                    "type": "string"
                },

                "data_availability": {
                    "type": "string"
                },

                "reproducibility_assessment": {
                    "type": "string"
                }
            },
            "required": [
                "computational_question",
                "datasets",
                "algorithm_or_model",
                "training_validation_test_design",
                "benchmark_methods",
                "performance_metrics",
                "external_validation",
                "risk_of_overfitting",
                "risk_of_data_leakage",
                "code_availability",
                "data_availability",
                "reproducibility_assessment"
            ]
        },

        # ====================================================
        # METHODS-PAPER-SPECIFIC
        # ====================================================

        "methods_paper": {
            "type": "object",
            "additionalProperties": False,
            "properties": {

                "methodological_innovation": {
                    "type": "string"
                },

                "benchmark_datasets": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "comparison_methods": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "performance_advantages": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "performance_tradeoffs": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    }
                },

                "implementation_availability": {
                    "type": "string"
                }
            },
            "required": [
                "methodological_innovation",
                "benchmark_datasets",
                "comparison_methods",
                "performance_advantages",
                "performance_tradeoffs",
                "implementation_availability"
            ]
        },

        # ====================================================
        # FINAL TAKEAWAY
        # ====================================================

        "key_takeaway": {
            "type": "string"
        }
    },

    "required": [
        "paper_metadata",
        "quick_read",
        "scientific_objective",
        "hypothesis",
        "background_rationale",
        "study_models",
        "experimental_design",
        "controls",
        "workflow_steps",
        "methods",
        "major_findings",
        "figures",
        "replicates_and_statistics",
        "reproducibility",
        "limitations",
        "open_questions",
        "questions_for_authors",
        "claim_evidence",
        "paper_critique",
        "basic_science",
        "clinical_trial",
        "bioinformatics",
        "methods_paper",
        "key_takeaway"
    ]
}

# Historical storage remains backward compatible, while new strict structured
# output must populate the comprehensive additions. This avoids making old JSON
# invalid solely because it predates experiment-level extraction.
PAPER_EVIDENCE_GENERATION_SCHEMA = copy.deepcopy(PAPER_EVIDENCE_SCHEMA)
PAPER_EVIDENCE_GENERATION_SCHEMA["required"].extend(["experimental_context", "experiments"])
PAPER_EVIDENCE_GENERATION_SCHEMA["properties"]["major_findings"]["items"]["required"].append("structured_subfindings")
