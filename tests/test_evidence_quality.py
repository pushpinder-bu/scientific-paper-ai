from app.evidence_quality import are_orthogonal,evidence_layers,reconcile_reader_facing_uncertainty,resolve_reporting_status


def item(kind,experiment,result="result"):
    return {"evidence_type":kind,"experiment":experiment,"result":result}


def test_sample_size_in_figure_legend_and_end_matter_availability_are_recovered():
    text="""Figure Legends\nPercent activity across 4 non-EL iPSC lines and 9 EL iPSC lines in calcium imaging.\nData and materials availability: Data and materials are available through the PORTAL repository.\n"""
    status=resolve_reporting_status(text,[{},{} ,{}])
    assert status["sample_size"]["status"]=="REPORTED_FOR_SOME_ASSAYS_ONLY"
    assert status["sample_size"]["assay_counts"][0]["assay"]=="calcium imaging"
    assert "PORTAL" in status["data_availability"]["statement"]
    caveat=reconcile_reader_facing_uncertainty("donor/line counts, independent differentiations, and code/data availability are unclear",status)
    assert "counts for every assay" in caveat and "code availability" in caveat and "code/data" not in caveat


def test_some_assays_reported_and_genuinely_absent_are_distinguished():
    partial=resolve_reporting_status("4 non-EL and 9 EL cell lines profiled in MitoTracker experiments",[{},{}])
    absent=resolve_reporting_status("Methods describe culture conditions only.",[{}])
    assert partial["sample_size"]["status"]=="REPORTED_FOR_SOME_ASSAYS_ONLY"
    assert absent["sample_size"]["status"]=="NOT_RECOVERED_FROM_AVAILABLE_TEXT"
    assert absent["data_availability"]["status"]=="NOT_RECOVERED_FROM_AVAILABLE_TEXT"


def test_same_rna_seq_or_two_genes_are_not_orthogonal():
    a=item("transcriptomics","Baseline bulk RNA-seq","Gene A increased")
    b=item("transcriptomics","Baseline RNA-seq","Gene B decreased")
    assert not are_orthogonal(a,b)
    assert len(evidence_layers([a,b]))==1


def test_rna_seq_and_functional_imaging_are_orthogonal():
    assert are_orthogonal(item("transcriptomics","Baseline RNA-seq"),item("functional imaging","Calcium imaging"))


def test_genetic_perturbation_and_rescue_are_distinct_causal_layers():
    ko=item("genetic perturbation","Gene knockout")
    rescue=item("genetic perturbation","Rescue re-expression")
    assert len(evidence_layers([ko,rescue]))==2


def test_external_projection_is_context_not_mechanistic_validation():
    layer=evidence_layers([item("external dataset projection","External cohort projection")])[0]
    assert layer["dimensions"]["modality"]=="other"
