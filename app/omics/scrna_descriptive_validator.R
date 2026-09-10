#!/usr/bin/env Rscript

# Descriptive-only analysis of deposited per-library scRNA count matrices.
# No hypothesis tests, normalization, integration, clustering, or reannotation.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 1) stop("Usage: scrna_descriptive_validator.R CONFIG_JSON")
for (package in c("jsonlite", "Matrix", "ggplot2")) {
  if (!requireNamespace(package, quietly = TRUE)) stop(package, " is required")
}

config <- jsonlite::read_json(args[[1]], simplifyVector = TRUE)
plan <- jsonlite::read_json(config$plan, simplifyVector = FALSE)
data_dir <- config$data_dir
output_dir <- config$output_dir
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

mappings <- plan$data_present$library_mappings
metadata_record <- plan$data_present$metadata_files[[1]]
metadata_path <- file.path(data_dir, metadata_record$filename)
metadata <- utils::read.csv(
  gzfile(metadata_path), row.names = 1, check.names = FALSE,
  stringsAsFactors = FALSE, na.strings = c("NA", "")
)
if (!("orig.ident" %in% colnames(metadata))) stop("Deposited metadata lacks orig.ident")
if (!(config$annotation_column %in% colnames(metadata))) {
  stop("Deposited metadata lacks annotation column: ", config$annotation_column)
}

all_states <- sort(unique(as.character(metadata[[config$annotation_column]])))
all_states <- all_states[!is.na(all_states)]
state_rows <- list()
audit_rows <- list()

find_companion <- function(matrix_filename, suffix) {
  sub("_matrix\\.mtx\\.gz$", suffix, matrix_filename, ignore.case = TRUE)
}

mapping_value <- function(mapping, name) {
  value <- mapping[[name]]
  if (is.null(value)) "" else as.character(value)
}

for (mapping in mappings) {
  library_id <- mapping_value(mapping, "processed_library_id")
  group_label <- mapping_value(mapping, "group_label")
  group_role <- mapping_value(mapping, "group_role")
  replicate_label <- mapping_value(mapping, "replicate_label")
  library_metadata <- metadata[metadata$orig.ident == library_id, , drop = FALSE]
  annotations <- as.character(library_metadata[[config$annotation_column]])
  total <- sum(!is.na(annotations))
  counts <- table(factor(annotations, levels = all_states), useNA = "no")
  for (state in all_states) {
    count <- as.integer(counts[[state]])
    state_rows[[length(state_rows) + 1L]] <- data.frame(
      library_id = library_id,
      group_label = group_label,
      group_role = group_role,
      replicate_label = replicate_label,
      annotation_column = config$annotation_column,
      state = state,
      annotated_cells = total,
      state_cells = count,
      state_percent = if (total > 0) 100 * count / total else NA_real_,
      stringsAsFactors = FALSE
    )
  }
  mcc_count <- sum(annotations %in% config$mcc_labels, na.rm = TRUE)
  state_rows[[length(state_rows) + 1L]] <- data.frame(
    library_id = library_id,
    group_label = group_label,
    group_role = group_role,
    replicate_label = replicate_label,
    annotation_column = config$annotation_column,
    state = "total_multiciliated",
    annotated_cells = total,
    state_cells = mcc_count,
    state_percent = if (total > 0) 100 * mcc_count / total else NA_real_,
    stringsAsFactors = FALSE
  )
}
state_table <- do.call(rbind, state_rows)
utils::write.csv(
  state_table, file.path(output_dir, "state_proportions_by_library.csv"),
  row.names = FALSE
)

plot_states <- unique(c(config$state_labels, config$mcc_labels, "total_multiciliated"))
plot_data <- state_table[state_table$state %in% plot_states, , drop = FALSE]
plot_data$state <- factor(plot_data$state, levels = plot_states)
state_plot <- ggplot2::ggplot(
  plot_data,
  ggplot2::aes(x = group_label, y = state_percent, color = group_role)
) +
  ggplot2::geom_point(
    ggplot2::aes(shape = replicate_label), size = 3.2,
    position = ggplot2::position_jitter(width = 0.08, height = 0)
  ) +
  ggplot2::stat_summary(fun = mean, geom = "crossbar", width = 0.45, linewidth = 0.5) +
  ggplot2::facet_wrap(~state, scales = "free_y", ncol = 3) +
  ggplot2::labs(
    x = NULL, y = "Cells (%)",
    title = "Deposited cell-state proportions by processed library",
    subtitle = "Points are libraries; crossbars are descriptive group means; no p-values"
  ) +
  ggplot2::theme_bw(base_size = 11) +
  ggplot2::theme(legend.position = "bottom", panel.grid.minor = ggplot2::element_blank())
ggplot2::ggsave(file.path(output_dir, "state_proportions.png"), state_plot, width = 10, height = 7, dpi = 300)
ggplot2::ggsave(file.path(output_dir, "state_proportions.pdf"), state_plot, width = 10, height = 7)

gene_rows <- list()
missing_genes <- character()
input_files <- c(config$plan, metadata_path)

for (mapping in mappings) {
  library_id <- mapping_value(mapping, "processed_library_id")
  matrix_filename <- mapping_value(mapping, "matrix_file")
  matrix_path <- file.path(data_dir, matrix_filename)
  barcode_path <- file.path(data_dir, find_companion(matrix_filename, "_barcodes.tsv.gz"))
  feature_path <- file.path(data_dir, find_companion(matrix_filename, "_features.tsv.gz"))
  input_files <- c(input_files, matrix_path, barcode_path, feature_path)

  barcodes <- utils::read.delim(gzfile(barcode_path), header = FALSE, stringsAsFactors = FALSE)[[1]]
  features <- utils::read.delim(
    gzfile(feature_path), header = FALSE, stringsAsFactors = FALSE,
    col.names = c("feature_id", "gene_symbol", "feature_type")
  )
  matrix_data <- Matrix::readMM(gzfile(matrix_path))
  if (nrow(matrix_data) != nrow(features) || ncol(matrix_data) != length(barcodes)) {
    stop("Matrix/feature/barcode dimensions disagree for library ", library_id)
  }

  library_metadata <- metadata[metadata$orig.ident == library_id, , drop = FALSE]
  deposited_ids <- rownames(library_metadata)
  stripped_ids <- sub("_[0-9]+$", "", deposited_ids)
  if (anyDuplicated(stripped_ids)) stop("Metadata barcode stripping is non-unique for ", library_id)
  metadata_index <- match(barcodes, stripped_ids)
  matched_raw <- which(!is.na(metadata_index))
  matched_metadata <- unique(metadata_index[matched_raw])
  audit_rows[[length(audit_rows) + 1L]] <- list(
    library_id = library_id,
    raw_matrix_cells = length(barcodes),
    deposited_metadata_cells = nrow(library_metadata),
    matched_cells = length(matched_raw),
    raw_cells_without_metadata = length(barcodes) - length(matched_raw),
    metadata_cells_without_raw_matrix = nrow(library_metadata) - length(matched_metadata),
    matching_rule = "Exact raw barcode matched after removing terminal Seurat merge suffix _[0-9]+ from deposited metadata row names."
  )
  matched_annotations <- as.character(
    library_metadata[[config$annotation_column]][metadata_index[matched_raw]]
  )
  intermediate_columns <- matched_raw[matched_annotations == config$intermediate_label]

  for (gene in config$target_genes) {
    feature_rows <- which(features$gene_symbol == gene)
    if (length(feature_rows) == 0) {
      missing_genes <- unique(c(missing_genes, gene))
      values <- numeric(length(intermediate_columns))
      gene_id <- NA_character_
      found <- FALSE
    } else {
      values <- if (length(intermediate_columns) > 0) {
        as.numeric(Matrix::colSums(matrix_data[feature_rows, intermediate_columns, drop = FALSE]))
      } else numeric()
      gene_id <- paste(unique(features$feature_id[feature_rows]), collapse = ";")
      found <- TRUE
    }
    n_cells <- length(values)
    gene_rows[[length(gene_rows) + 1L]] <- data.frame(
      library_id = library_id,
      group_label = mapping_value(mapping, "group_label"),
      group_role = mapping_value(mapping, "group_role"),
      replicate_label = mapping_value(mapping, "replicate_label"),
      annotation_column = config$annotation_column,
      selected_cell_state = config$intermediate_label,
      intermediate_cells = n_cells,
      gene_symbol = gene,
      gene_identifier = gene_id,
      gene_found = found,
      expressing_cells = sum(values > 0),
      fraction_expressing = if (n_cells > 0) mean(values > 0) else NA_real_,
      mean_raw_expression = if (n_cells > 0) mean(values) else NA_real_,
      pseudobulk_raw_count = sum(values),
      stringsAsFactors = FALSE
    )
  }
  rm(matrix_data)
  invisible(gc())
}

gene_table <- do.call(rbind, gene_rows)
utils::write.csv(
  gene_table, file.path(output_dir, "target_gene_expression_by_library.csv"),
  row.names = FALSE
)

gene_plot_data <- rbind(
  transform(gene_table, metric = "Fraction expressing", value = 100 * fraction_expressing),
  transform(gene_table, metric = "Mean raw expression", value = mean_raw_expression)
)
gene_plot <- ggplot2::ggplot(
  gene_plot_data,
  ggplot2::aes(x = group_label, y = value, color = group_role)
) +
  ggplot2::geom_point(
    ggplot2::aes(shape = replicate_label), size = 3.2,
    position = ggplot2::position_jitter(width = 0.08, height = 0)
  ) +
  ggplot2::stat_summary(fun = mean, geom = "crossbar", width = 0.45, linewidth = 0.5) +
  ggplot2::facet_grid(metric ~ gene_symbol, scales = "free_y") +
  ggplot2::labs(
    x = NULL, y = NULL,
    title = paste("Deposited raw expression in", config$intermediate_label, "cells"),
    subtitle = "Points are libraries; crossbars are descriptive group means; no p-values"
  ) +
  ggplot2::theme_bw(base_size = 11) +
  ggplot2::theme(legend.position = "bottom", panel.grid.minor = ggplot2::element_blank())
ggplot2::ggsave(file.path(output_dir, "target_gene_expression.png"), gene_plot, width = 11, height = 6.5, dpi = 300)
ggplot2::ggsave(file.path(output_dir, "target_gene_expression.pdf"), gene_plot, width = 11, height = 6.5)

group_mean <- function(table, state) {
  subset <- table[table$state == state, , drop = FALSE]
  means <- tapply(subset$state_percent, subset$group_role, mean, na.rm = TRUE)
  list(control = unname(means[["control"]]), perturbation = unname(means[["perturbation"]]))
}
direction <- function(control, perturbation) {
  if (is.na(control) || is.na(perturbation)) return("indeterminate")
  if (perturbation < control) "perturbation_lower" else if (perturbation > control) "perturbation_higher" else "no_difference"
}
composition_results <- list()
for (state in unique(c(config$state_labels, "total_multiciliated"))) {
  means <- group_mean(state_table, state)
  composition_results[[state]] <- list(
    control_library_mean_percent = means$control,
    perturbation_library_mean_percent = means$perturbation,
    observed_direction = direction(means$control, means$perturbation),
    library_values = lapply(seq_len(nrow(state_table[state_table$state == state, ])), function(i) {
      row <- state_table[state_table$state == state, ][i, ]
      list(library_id = row$library_id, group_role = row$group_role, percent = row$state_percent, cells = row$state_cells)
    })
  )
}

gene_results <- list()
for (gene in config$target_genes) {
  rows <- gene_table[gene_table$gene_symbol == gene, , drop = FALSE]
  metric_results <- list()
  for (metric in c("fraction_expressing", "mean_raw_expression", "pseudobulk_raw_count")) {
    means <- tapply(rows[[metric]], rows$group_role, mean, na.rm = TRUE)
    control <- unname(means[["control"]])
    perturbation <- unname(means[["perturbation"]])
    metric_results[[metric]] <- list(
      control_library_mean = control,
      perturbation_library_mean = perturbation,
      observed_direction = direction(control, perturbation)
    )
  }
  metric_results$library_values <- lapply(seq_len(nrow(rows)), function(i) {
    as.list(rows[i, c("library_id", "group_role", "intermediate_cells", "fraction_expressing", "mean_raw_expression", "pseudobulk_raw_count")])
  })
  gene_results[[gene]] <- metric_results
}

claim_components <- unlist(plan$claim_scope$testable_components)
composition_prediction <- if (any(grepl("deplet|reduc|lower", claim_components, ignore.case = TRUE))) "perturbation_lower" else "unspecified"
expression_prediction <- if (any(grepl("downregulat|decreas|lower", claim_components, ignore.case = TRUE))) "perturbation_lower" else "unspecified"
composition_observed <- c(
  composition_results[[config$state_labels[[1]]]]$observed_direction,
  composition_results$total_multiciliated$observed_direction
)
expression_observed <- unlist(lapply(gene_results, function(item) c(
  item$fraction_expressing$observed_direction,
  item$mean_raw_expression$observed_direction
)))
score_component <- function(observed, predicted) {
  if (predicted == "unspecified" || length(observed) == 0) return("indeterminate")
  matches <- sum(observed == predicted)
  if (matches == length(observed)) "consistent" else if (matches > 0) "partially_consistent" else "inconsistent"
}
component_agreement <- list(
  state_composition = score_component(composition_observed, composition_prediction),
  target_gene_expression = score_component(expression_observed, expression_prediction)
)
agreements <- unlist(component_agreement)
overall_agreement <- if (all(agreements == "consistent")) {
  "consistent"
} else if (all(agreements == "inconsistent")) {
  "inconsistent"
} else if (all(agreements == "indeterminate")) {
  "indeterminate"
} else {
  "partially_consistent"
}

result <- list(
  claim_id = plan$claim_id,
  dataset = plan$dataset,
  analyses_performed = c(
    "Deposited annotation composition by processed library",
    "Raw target-gene expression summaries in the deposited Intermediate annotation"
  ),
  expected_directions_from_claim = list(
    state_composition = composition_prediction,
    target_gene_expression = expression_prediction,
    source_components = claim_components
  ),
  observed_results = list(
    state_composition = composition_results,
    target_gene_expression = gene_results
  ),
  direction_of_effect = list(
    state_composition = composition_observed,
    target_gene_expression = expression_observed
  ),
  agreement_with_claim = overall_agreement,
  component_agreement = component_agreement,
  limitations = c(
    "Descriptive library-level analysis only; biological replicate independence and pairing remain unconfirmed.",
    "No treatment-effect p-values or confidence intervals were calculated.",
    "Deposited annotations were used without reclustering or reannotation.",
    "Pseudobulk raw counts are library-size dependent and are reported without inferential comparison.",
    "The integrated raw-count matrix was not required because six per-library raw matrices were available."
  ),
  audit = list(
    exact_input_files = unique(normalizePath(input_files)),
    cell_matching_by_library = audit_rows,
    annotation_column_used = config$annotation_column,
    selected_intermediate_label = config$intermediate_label,
    treatment_and_library_mapping = mappings,
    gene_identifiers_used = lapply(config$target_genes, function(gene) {
      rows <- gene_table[gene_table$gene_symbol == gene & gene_table$gene_found, ]
      list(gene_symbol = gene, feature_identifiers = unique(rows$gene_identifier))
    }),
    missing_genes = missing_genes,
    cells_removed = lapply(audit_rows, function(item) list(
      library_id = item$library_id,
      raw_cells_without_metadata = item$raw_cells_without_metadata,
      reason = "Raw barcode lacked a matching deposited metadata row and was excluded from annotation-dependent summaries."
    )),
    software_versions = list(
      R = R.version.string,
      Matrix = as.character(utils::packageVersion("Matrix")),
      ggplot2 = as.character(utils::packageVersion("ggplot2")),
      jsonlite = as.character(utils::packageVersion("jsonlite"))
    )
  ),
  inferential_testing_performed = FALSE,
  biological_claim_validated = FALSE
)
jsonlite::write_json(
  result, file.path(output_dir, "descriptive_validation.json"),
  auto_unbox = TRUE, pretty = TRUE, null = "null", na = "null", digits = 10
)
cat("Descriptive-only validation completed; no inferential tests were run.\n")

