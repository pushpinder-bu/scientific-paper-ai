#!/usr/bin/env Rscript

# Read-only identity/provenance inspection for the C001 MCC representations.
suppressPackageStartupMessages({
  library(jsonlite)
  library(rhdf5)
})

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 3L) stop("usage: c001_identity_inspector.R <mccs.rds> <mcc.h5ad> <output.json>")
rds_path <- normalizePath(args[[1]], mustWork = TRUE)
h5_path <- normalizePath(args[[2]], mustWork = TRUE)
output_path <- args[[3]]

read_h5_strings <- function(path, name) {
  value <- h5read(path, name)
  if (is.list(value) && all(c("categories", "codes") %in% names(value))) {
    categories <- as.character(value$categories)
    codes <- as.integer(value$codes)
    answer <- rep(NA_character_, length(codes))
    valid <- codes >= 0L & codes < length(categories)
    answer[valid] <- categories[codes[valid] + 1L]
    return(answer)
  }
  if (is.factor(value)) as.character(value) else as.character(value)
}

obj <- readRDS(rds_path)
if (!inherits(obj, "Seurat")) stop("Expected the inspected MCC resource to be a Seurat object")
rds_cells <- colnames(obj)
rds_features <- rownames(obj[["RNA"]])
rds_meta <- obj[[]]
h5_cells <- read_h5_strings(h5_path, "obs/_index")
h5_ensembl <- read_h5_strings(h5_path, "var/_index")
h5_symbols <- read_h5_strings(h5_path, "var/feature_name")

counts_values <- obj[["RNA"]]@counts@x
sample_n <- min(length(counts_values), 100000L)
sample_values <- if (sample_n) counts_values[seq_len(sample_n)] else numeric()

replicate_table <- if (all(c("orig.ident", "replicate") %in% colnames(rds_meta))) {
  tab <- table(rds_meta$orig.ident, rds_meta$replicate, useNA = "always")
  populated <- which(rowSums(tab) > 0)
  lapply(populated, function(i) list(
    orig_ident = rownames(tab)[[i]],
    counts = setNames(as.list(as.integer(tab[i, ])), ifelse(is.na(colnames(tab)), "NA", colnames(tab)))
  ))
} else NULL

symbol_positions <- match(rds_features, h5_symbols)
ensembl_positions <- match(rds_features, h5_ensembl)
either_positions <- ifelse(!is.na(symbol_positions), symbol_positions, ensembl_positions)
report <- list(
  inspection_type = "read_only_identity_and_representation_check",
  inputs = list(rds = rds_path, h5ad = h5_path),
  biological_analysis_performed = FALSE,
  rds = list(
    class = class(obj), cells = length(rds_cells), features = length(rds_features),
    unique_cells = !anyDuplicated(rds_cells), unique_features = !anyDuplicated(rds_features),
    rna_counts_storage = "Seurat RNA counts slot",
    sampled_nonzero_values = sample_n,
    sampled_values_all_integer = all(abs(sample_values - round(sample_values)) < 1e-8),
    interpretation = "Non-integer values in the RNA counts slot are consistent with SoupX-corrected count-like data, not untouched integer UMI counts.",
    replicate_by_orig_ident = replicate_table
  ),
  h5ad = list(
    cells = length(h5_cells), genes = length(h5_symbols),
    unique_cells = !anyDuplicated(h5_cells), unique_ensembl_ids = !anyDuplicated(h5_ensembl),
    unique_gene_symbols = !anyDuplicated(h5_symbols),
    identifiers = list(cell_barcodes = "obs/_index", ensembl_ids = "var/_index", gene_symbols = "var/feature_name"),
    representations = list(X = "normalized expression", raw_X = "integer raw counts", SoupX_layer = "SoupX-corrected real-valued counts")
  ),
  cross_representation_identity = list(
    cell_set_exact = setequal(rds_cells, h5_cells),
    cell_order_exact = identical(rds_cells, h5_cells),
    rds_features_found_by_h5ad_gene_symbol = sum(!is.na(symbol_positions)),
    rds_features_found_by_h5ad_ensembl_id = sum(!is.na(ensembl_positions)),
    rds_features_found_by_either_identifier = sum(!is.na(either_positions)),
    rds_feature_count = length(rds_features),
    all_rds_features_found_by_h5ad_identifier = all(!is.na(either_positions)),
    matched_feature_positions_strictly_increasing = all(diff(either_positions[!is.na(either_positions)]) > 0),
    interpretation = "Cell identity is verified only when both set and order comparisons are true; feature matching is reported explicitly and never inferred from dimensions."
  )
)

dir.create(dirname(output_path), recursive = TRUE, showWarnings = FALSE)
write_json(report, output_path, pretty = TRUE, auto_unbox = TRUE, na = "null")
