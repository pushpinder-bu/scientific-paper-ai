#!/usr/bin/env Rscript

# Replicate-aware analysis of author-retained cells and deposited annotations.
# This does not perform QC, normalization at cell level, integration, clustering,
# reannotation, pathway analysis, or additional hypothesis testing.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("Usage: scrna_replicate_validator.R CONFIG_JSON")
for (p in c("jsonlite", "Matrix", "edgeR", "ggplot2")) {
  if (!requireNamespace(p, quietly = TRUE)) stop(p, " is required")
}
cfg <- jsonlite::read_json(args[[1]], simplifyVector = TRUE)
plan <- jsonlite::read_json(cfg$plan, simplifyVector = FALSE)
claims_doc <- jsonlite::read_json(cfg$claims, simplifyVector = FALSE)
map_doc <- jsonlite::read_json(cfg$claim_dataset_map, simplifyVector = FALSE)
desc <- jsonlite::read_json(cfg$descriptive_validation, simplifyVector = FALSE)
if (!isTRUE(cfg$biological_replicates_confirmed) || isTRUE(cfg$replicates_paired)) {
  stop("This analysis requires confirmed biological replicates and an unpaired design")
}
out <- cfg$output_dir
plot_dir <- file.path(out, "plots")
dir.create(plot_dir, recursive = TRUE, showWarnings = FALSE)
set.seed(cfg$random_seed)

claim <- Filter(function(x) identical(x$claim_id, plan$claim_id), claims_doc$claims)[[1]]
mapped_claim <- Filter(function(x) identical(x$claim_id, plan$claim_id), map_doc$claims)[[1]]
claim_components <- unlist(mapped_claim$testable_components)
predicted_lower <- any(grepl("deplet|downregulat|reduc|lower", claim_components, ignore.case = TRUE))
if (!predicted_lower) stop("Claim-derived expected direction is not machine-resolvable as lower/depleted")

mappings <- plan$data_present$library_mappings
role <- vapply(mappings, function(x) as.character(x$group_role), character(1))
role_counts <- table(role)
if (!all(c("control", "perturbation") %in% names(role_counts)) ||
    unname(role_counts[["control"]]) != 3L ||
    unname(role_counts[["perturbation"]]) != 3L || length(role_counts) != 2L) {
  stop("Expected exactly three control and three perturbation biological replicates")
}
libraries <- vapply(mappings, function(x) as.character(x$processed_library_id), character(1))
if (anyDuplicated(libraries)) stop("Library IDs are not unique")

state_long <- utils::read.csv(cfg$state_proportions, check.names = FALSE)
states <- unique(c(cfg$state_labels, cfg$mcc_labels, "total_multiciliated"))
state_long <- state_long[state_long$state %in% states, ]
exact_unpaired <- function(values, roles) {
  obs <- mean(values[roles == "perturbation"]) - mean(values[roles == "control"])
  assignments <- combn(seq_along(values), sum(roles == "perturbation"), simplify = FALSE)
  null <- vapply(assignments, function(idx) mean(values[idx]) - mean(values[-idx]), numeric(1))
  p <- mean(abs(null) >= abs(obs) - sqrt(.Machine$double.eps))
  list(difference = obs, p_value = p, permutations = length(null))
}
state_stats <- list()
for (s in states) {
  x <- state_long[state_long$state == s, ]
  x <- x[match(libraries, x$library_id), ]
  test <- exact_unpaired(x$state_percent, x$group_role)
  ctl <- x$state_percent[x$group_role == "control"]
  trt <- x$state_percent[x$group_role == "perturbation"]
  all_zero <- all(trt == 0) || all(ctl == 0)
  fold <- if (mean(ctl) > 0) mean(trt) / mean(ctl) else NA_real_
  state_stats[[length(state_stats) + 1L]] <- data.frame(
    state = s, control_mean_percent = mean(ctl), control_median_percent = median(ctl),
    perturbation_mean_percent = mean(trt), perturbation_median_percent = median(trt),
    absolute_difference_percentage_points = test$difference,
    fold_change_perturbation_over_control = fold,
    effect_direction = if (test$difference < 0) "perturbation_lower" else if (test$difference > 0) "perturbation_higher" else "no_difference",
    exact_unpaired_permutation_p_value = test$p_value,
    permutations_evaluated = test$permutations,
    boundary_condition = if (all_zero) "one_group_all_zero; exact test reported but conventional asymptotic tests are poorly behaved" else "none",
    replicate_values_control_percent = paste(signif(ctl, 8), collapse = ";"),
    replicate_values_perturbation_percent = paste(signif(trt, 8), collapse = ";"),
    stringsAsFactors = FALSE
  )
}
state_stats <- do.call(rbind, state_stats)
utils::write.csv(state_stats, file.path(out, "cell_state_statistics.csv"), row.names = FALSE)

metadata_file <- plan$data_present$metadata_files[[1]]$filename
metadata_path <- file.path(cfg$data_dir, metadata_file)
metadata <- utils::read.csv(gzfile(metadata_path), row.names = 1, check.names = FALSE,
                            stringsAsFactors = FALSE, na.strings = c("NA", ""))
if (!(cfg$annotation_column %in% names(metadata))) stop("Annotation column unavailable")
find_companion <- function(f, suffix) sub("_matrix\\.mtx\\.gz$", suffix, f, ignore.case = TRUE)
pseudobulk <- NULL
sample_rows <- list()
feature_ref <- NULL
input_files <- c(cfg$claims, cfg$claim_dataset_map, cfg$plan,
                 cfg$descriptive_validation, cfg$state_proportions,
                 cfg$target_gene_expression, metadata_path)

for (i in seq_along(mappings)) {
  m <- mappings[[i]]
  lib <- as.character(m$processed_library_id)
  matrix_file <- as.character(m$matrix_file)
  paths <- c(matrix = file.path(cfg$data_dir, matrix_file),
             barcode = file.path(cfg$data_dir, find_companion(matrix_file, "_barcodes.tsv.gz")),
             feature = file.path(cfg$data_dir, find_companion(matrix_file, "_features.tsv.gz")))
  input_files <- c(input_files, paths)
  barcodes <- utils::read.delim(gzfile(paths[["barcode"]]), header = FALSE, stringsAsFactors = FALSE)[[1]]
  features <- utils::read.delim(gzfile(paths[["feature"]]), header = FALSE, stringsAsFactors = FALSE,
                                col.names = c("feature_id", "gene_symbol", "feature_type"))
  mat <- Matrix::readMM(gzfile(paths[["matrix"]]))
  if (nrow(mat) != nrow(features) || ncol(mat) != length(barcodes)) stop("Dimension mismatch: ", lib)
  if (is.null(feature_ref)) feature_ref <- features else if (!identical(feature_ref$feature_id, features$feature_id)) stop("Feature order differs: ", lib)
  lib_meta <- metadata[metadata$orig.ident == lib, , drop = FALSE]
  stripped <- sub("_[0-9]+$", "", rownames(lib_meta))
  if (anyDuplicated(stripped)) stop("Non-unique stripped metadata barcodes: ", lib)
  idx <- match(barcodes, stripped)
  matched <- which(!is.na(idx))
  ann <- as.character(lib_meta[[cfg$annotation_column]][idx[matched]])
  selected <- matched[!is.na(ann) & ann == cfg$intermediate_label]
  pb <- Matrix::rowSums(mat[, selected, drop = FALSE])
  pseudobulk <- cbind(pseudobulk, pb)
  sample_rows[[i]] <- data.frame(
    library_id = lib, treatment = if (m$group_role == "control") "DMSO" else "Ribociclib",
    group_role = as.character(m$group_role), biological_replicate = as.character(m$replicate_label),
    independent_biological_replicate = TRUE, paired = FALSE,
    raw_matrix_cells = length(barcodes), author_retained_metadata_cells = nrow(lib_meta),
    matched_author_retained_cells = length(matched), intermediate_cells = length(selected),
    excluded_raw_cells_without_deposited_metadata = length(barcodes) - length(matched),
    excluded_matched_non_intermediate_cells = length(matched) - length(selected),
    pseudobulk_library_size_raw_counts = sum(pb), stringsAsFactors = FALSE
  )
  rm(mat); invisible(gc())
}
colnames(pseudobulk) <- libraries
rownames(pseudobulk) <- feature_ref$feature_id
sample_meta <- do.call(rbind, sample_rows)
utils::write.csv(sample_meta, file.path(out, "pseudobulk_sample_metadata.csv"), row.names = FALSE)
counts_out <- data.frame(feature_id = feature_ref$feature_id, gene_symbol = feature_ref$gene_symbol,
                         as.data.frame(pseudobulk, check.names = FALSE), check.names = FALSE)
con <- gzfile(file.path(out, "pseudobulk_counts.csv.gz"), "wt")
utils::write.csv(counts_out, con, row.names = FALSE); close(con)

treatment <- factor(sample_meta$treatment, levels = c("DMSO", "Ribociclib"))
y <- edgeR::DGEList(counts = pseudobulk, genes = feature_ref[, c("feature_id", "gene_symbol")], group = treatment)
keep <- edgeR::filterByExpr(y, design = model.matrix(~ treatment))
removed <- sum(!keep); retained <- sum(keep)
y <- y[keep, , keep.lib.sizes = FALSE]
y <- edgeR::calcNormFactors(y, method = "TMM")
design <- model.matrix(~ treatment)
y <- edgeR::estimateDisp(y, design, robust = TRUE)
fit <- edgeR::glmQLFit(y, design, robust = TRUE)
qlf <- edgeR::glmQLFTest(fit, coef = "treatmentRibociclib")
de <- edgeR::topTags(qlf, n = Inf, sort.by = "none")$table
de$feature_id <- rownames(de)
if (!("gene_symbol" %in% names(de))) {
  de$gene_symbol <- feature_ref$gene_symbol[match(de$feature_id, feature_ref$feature_id)]
}
de$direction <- ifelse(de$logFC < 0, "Ribociclib_lower", ifelse(de$logFC > 0, "Ribociclib_higher", "no_difference"))
utils::write.csv(de, file.path(out, "pseudobulk_DE_all.csv"), row.names = FALSE)

logcpm <- edgeR::cpm(y, log = TRUE, prior.count = 2)
target_rows <- list()
for (gene in cfg$target_genes) {
  ids <- feature_ref$feature_id[feature_ref$gene_symbol == gene]
  present <- intersect(ids, de$feature_id)
  if (!length(present)) {
    target_rows[[length(target_rows) + 1L]] <- data.frame(gene_symbol = gene, gene_identifier = paste(ids, collapse = ";"),
      retained_for_DE = FALSE, log2_fold_change = NA, raw_p_value = NA, FDR = NA,
      direction = "unavailable_after_filtering", control_mean_logCPM = NA, perturbation_mean_logCPM = NA,
      replicate_logCPM_control = NA, replicate_logCPM_perturbation = NA, stringsAsFactors = FALSE)
  } else {
    id <- present[[1]]; d <- de[de$feature_id == id, ][1, ]; vals <- logcpm[id, ]
    target_rows[[length(target_rows) + 1L]] <- data.frame(
      gene_symbol = gene, gene_identifier = id, retained_for_DE = TRUE,
      log2_fold_change = d$logFC, raw_p_value = d$PValue, FDR = d$FDR,
      direction = d$direction, control_mean_logCPM = mean(vals[treatment == "DMSO"]),
      perturbation_mean_logCPM = mean(vals[treatment == "Ribociclib"]),
      replicate_logCPM_control = paste(paste(libraries[treatment == "DMSO"], signif(vals[treatment == "DMSO"], 8), sep = "="), collapse = ";"),
      replicate_logCPM_perturbation = paste(paste(libraries[treatment == "Ribociclib"], signif(vals[treatment == "Ribociclib"], 8), sep = "="), collapse = ";"), stringsAsFactors = FALSE)
  }
}
target_stats <- do.call(rbind, target_rows)
utils::write.csv(target_stats, file.path(out, "target_gene_statistics.csv"), row.names = FALSE)

# Compact plots: biological-replicate points remain the visible observational units.
compact_states <- state_long[state_long$state %in% c(cfg$state_labels[[1]], "total_multiciliated"), ]
compact_states$display_state <- factor(compact_states$state,
  levels = c(cfg$state_labels[[1]], "total_multiciliated"), labels = c("S-like", "Total multiciliated"))
p1 <- ggplot2::ggplot(compact_states, ggplot2::aes(group_label, state_percent, color = group_role)) +
  ggplot2::geom_point(size = 2.7, position = ggplot2::position_jitter(width = .06, height = 0)) +
  ggplot2::stat_summary(fun = mean, geom = "crossbar", width = .42, linewidth = .45) +
  ggplot2::facet_wrap(~display_state, scales = "free_y", nrow = 1) +
  ggplot2::labs(x = NULL, y = "Author-annotated cells (%)", color = NULL) +
  ggplot2::theme_classic(base_size = 10) + ggplot2::theme(legend.position = "none", strip.background = ggplot2::element_blank())
ggplot2::ggsave(file.path(plot_dir, "cell_state_validation.png"), p1, width = 6.5, height = 2.9, dpi = 300)
ggplot2::ggsave(file.path(plot_dir, "cell_state_validation.pdf"), p1, width = 6.5, height = 2.9)

plot_gene <- do.call(rbind, lapply(cfg$target_genes, function(g) {
  ids <- intersect(feature_ref$feature_id[feature_ref$gene_symbol == g], rownames(logcpm));
  if (!length(ids)) return(NULL)
  data.frame(gene = g, library_id = libraries, treatment = treatment, logCPM = logcpm[ids[[1]], ])
}))
p2 <- ggplot2::ggplot(plot_gene, ggplot2::aes(treatment, logCPM, color = treatment)) +
  ggplot2::geom_point(size = 2.4, position = ggplot2::position_jitter(width = .06, height = 0)) +
  ggplot2::stat_summary(fun = mean, geom = "crossbar", width = .42, linewidth = .45) +
  ggplot2::facet_wrap(~gene, scales = "free_y", nrow = 1) +
  ggplot2::labs(x = NULL, y = "TMM-normalized logCPM", color = NULL) +
  ggplot2::theme_classic(base_size = 9) + ggplot2::theme(legend.position = "none", strip.background = ggplot2::element_blank())
ggplot2::ggsave(file.path(plot_dir, "target_gene_validation.png"), p2, width = 7.2, height = 2.6, dpi = 300)
ggplot2::ggsave(file.path(plot_dir, "target_gene_validation.pdf"), p2, width = 7.2, height = 2.6)

state_major <- state_stats[state_stats$state %in% c(cfg$state_labels[[1]], "total_multiciliated"), ]
state_direction <- all(state_major$effect_direction == "perturbation_lower")
gene_direction <- all(target_stats$direction[target_stats$retained_for_DE] == "Ribociclib_lower")
state_replicate_consistency <- all(vapply(c(cfg$state_labels[[1]], "total_multiciliated"), function(s) {
  x <- state_long[state_long$state == s, ]; max(x$state_percent[x$group_role == "perturbation"]) < min(x$state_percent[x$group_role == "control"])
}, logical(1)))
gene_replicate_consistency <- all(vapply(cfg$target_genes, function(g) {
  z <- plot_gene[plot_gene$gene == g, ]; max(z$logCPM[z$treatment == "Ribociclib"]) < min(z$logCPM[z$treatment == "DMSO"])
}, logical(1)))
stat_reasonable <- all(state_major$exact_unpaired_permutation_p_value <= .1) && all(target_stats$raw_p_value[target_stats$retained_for_DE] < .05)
classification <- if (state_direction && gene_direction && state_replicate_consistency && gene_replicate_consistency && stat_reasonable) "SUPPORTED" else if (state_direction || gene_direction) "PARTIALLY_SUPPORTED" else "NOT_SUPPORTED"
classification_reason <- if (classification == "SUPPORTED") {
  "Both major testable components move in the claim-predicted direction, all treatment replicate values are separated from controls for the predefined summaries, and replicate-aware tests provide evidence despite n=3 per group. This supports only the deposited-data components, not the full mechanism."
} else if (classification == "PARTIALLY_SUPPORTED") {
  "At least one testable component moves in the predicted direction, but replicate consistency or statistical evidence is incomplete; small n limits certainty."
} else "The major tested components do not move in the claim-predicted direction despite adequate deposited data."

versions <- list(R = R.version.string, edgeR = as.character(utils::packageVersion("edgeR")),
                 Matrix = as.character(utils::packageVersion("Matrix")), ggplot2 = as.character(utils::packageVersion("ggplot2")),
                 jsonlite = as.character(utils::packageVersion("jsonlite")))
result <- list(
  claim_id = plan$claim_id, claim = claim$claim, dataset = plan$dataset,
  validation_level = "replicate_aware_author_processed",
  experimental_units = list(DMSO = 3, Ribociclib = 3, unit = "independent mTEC biological replicate", paired = FALSE),
  expected_direction_source = list(testable_components = claim_components, derived_prediction = "Ribociclib_lower"),
  cell_state_results = lapply(seq_len(nrow(state_stats)), function(i) as.list(state_stats[i, ])),
  gene_expression_results = lapply(seq_len(nrow(target_stats)), function(i) as.list(target_stats[i, ])),
  direction_consistency = list(cell_states = state_direction, target_genes = gene_direction),
  replicate_consistency = list(cell_states_complete_separation = state_replicate_consistency,
                               target_genes_complete_separation = gene_replicate_consistency),
  statistical_evidence = list(
    cell_states = "Two-sided exact unpaired label-permutation test over all 20 allocations of 3 versus 3 libraries.",
    genes = "edgeR quasi-likelihood negative-binomial GLM with design ~ treatment; TMM normalization; robust dispersion estimation.",
    interpretation = "Evidence is interpreted with effect direction, magnitude, and replicate consistency; p-values are not used alone."
  ),
  audit = list(
    exact_input_files = unique(normalizePath(input_files)), treatment_mapping = sample_meta[, c("library_id", "treatment", "biological_replicate")],
    biological_replicate_definition = "Three independent replicate mTEC cultures per treatment; A/B/C are not treated as paired.",
    annotation_column = cfg$annotation_column, selected_cell_state = cfg$intermediate_label,
    pseudobulk_construction = "Raw RNA counts summed across author-retained, metadata-matched Intermediate cells independently for each library.",
    sample_cell_accounting = sample_rows, normalization = "edgeR TMM library-size normalization",
    filtering = list(method = "edgeR filterByExpr with design ~ treatment", genes_retained = retained, genes_removed = removed),
    statistical_model = "edgeR quasi-likelihood GLM: ~ treatment; unpaired; Ribociclib coefficient relative to DMSO",
    random_seed = cfg$random_seed, software_versions = versions
  ),
  limitations = c(
    "Only three independent biological replicates per condition; exact composition-test resolution is coarse and uncertainty remains substantial.",
    "Author-retained cells and deposited annotations were used; no independent QC, preprocessing, clustering, or reannotation was performed.",
    "Cell-state proportions are compositional and were tested as predefined library-level summaries without a count-based compositional model.",
    "This analysis tests deposited scRNA-seq components and cannot establish the complete Cyclin D1-CDK4/6 biological mechanism."
  ),
  classification = classification, classification_reason = classification_reason,
  independent_preprocessing_performed = FALSE, biological_mechanism_proven = FALSE
)
jsonlite::write_json(result, file.path(out, "replicate_aware_validation.json"), pretty = TRUE, auto_unbox = TRUE, na = "null", digits = 12)

target_lines <- apply(target_stats, 1, function(z) sprintf("- %s: log2FC %s, p %s, FDR %s (%s)", z[["gene_symbol"]], signif(as.numeric(z[["log2_fold_change"]]), 4), signif(as.numeric(z[["raw_p_value"]]), 4), signif(as.numeric(z[["FDR"]]), 4), z[["direction"]]))
summary_lines <- c(
  paste0("# Replicate-aware evidence check: ", plan$claim_id), "",
  paste0("**Classification: ", classification, "**"), "", classification_reason, "",
  "## Cell-state composition", "",
  apply(state_major, 1, function(z) sprintf("- %s: DMSO mean %s%%; Ribociclib mean %s%%; difference %s percentage points; exact unpaired p=%s.", z[["state"]], signif(as.numeric(z[["control_mean_percent"]]), 4), signif(as.numeric(z[["perturbation_mean_percent"]]), 4), signif(as.numeric(z[["absolute_difference_percentage_points"]]), 4), signif(as.numeric(z[["exact_unpaired_permutation_p_value"]]), 4))), "",
  "## Intermediate-cell pseudobulk", "", target_lines, "",
  "## Scope and limitations", "",
  "This checks replicate-aware support in author-processed deposited data. It does not independently preprocess the cells or prove the biological mechanism.",
  "With n=3 per group, statistical uncertainty remains material; significance is not used as the sole support criterion."
)
writeLines(summary_lines, file.path(out, "validation_summary.md"))
cat("Classification:", classification, "\n")
