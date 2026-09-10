#!/usr/bin/env Rscript

# Metadata-only inspection. This script never normalizes, clusters, tests, or
# exports expression matrices.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) {
  stop("Usage: r_object_inspector.R INPUT_RDS OUTPUT_JSON")
}
if (!requireNamespace("jsonlite", quietly = TRUE)) {
  stop("The jsonlite R package is required")
}

input_path <- args[[1]]
output_path <- args[[2]]

as_dims <- function(x) {
  value <- tryCatch(dim(x), error = function(e) NULL)
  if (is.null(value)) NULL else as.integer(value)
}

or_default <- function(left, right) {
  if (is.null(left)) right else left
}

safe_slot <- function(object, name, default = NULL) {
  if (!isS4(object) || !(name %in% slotNames(object))) return(default)
  tryCatch(slot(object, name), error = function(e) default)
}

summarize_metadata <- function(metadata, max_categorical_values = 100L) {
  if (is.null(metadata) || ncol(metadata) == 0) return(list())

  summaries <- lapply(colnames(metadata), function(column_name) {
    values <- metadata[[column_name]]
    data_type <- paste(class(values), collapse = "/")
    na_count <- sum(is.na(values))

    if (is.numeric(values)) {
      observed <- values[!is.na(values)]
      if (length(observed) == 0) {
        statistics <- list(min = NULL, median = NULL, mean = NULL, max = NULL)
      } else {
        statistics <- list(
          min = as.numeric(min(observed)),
          median = as.numeric(stats::median(observed)),
          mean = as.numeric(mean(observed)),
          max = as.numeric(max(observed))
        )
      }
      return(c(
        list(column_name = column_name, data_type = data_type),
        statistics,
        list(na_count = na_count)
      ))
    }

    observed <- as.character(values[!is.na(values)])
    unique_count <- length(unique(observed))
    result <- list(
      column_name = column_name,
      data_type = data_type,
      unique_value_count = unique_count,
      na_count = na_count
    )
    if (unique_count <= max_categorical_values) {
      counts <- sort(table(observed, useNA = "no"), decreasing = TRUE)
      result$value_counts <- lapply(seq_along(counts), function(index) {
        list(value = names(counts)[[index]], count = as.integer(counts[[index]]))
      })
    }
    result
  })
  names(summaries) <- colnames(metadata)
  summaries
}

read_object <- function(path) {
  raw_connection <- file(path, open = "rb")
  physical_magic <- readBin(raw_connection, what = "raw", n = 2)
  close(raw_connection)

  is_gzip <- identical(physical_magic, as.raw(c(0x1f, 0x8b)))
  if (!is_gzip) return(readRDS(path))

  probe <- gzfile(path, open = "rb")
  inner_magic <- readBin(probe, what = "raw", n = 2)
  close(probe)

  outer <- gzfile(path, open = "rb")
  if (identical(inner_magic, as.raw(c(0x1f, 0x8b)))) {
    # Some GEO deposits add a .gz wrapper around an RDS that was already
    # compressed by saveRDS(). Stream both layers; do not materialize the
    # potentially much larger inner file on disk.
    nested <- gzcon(outer)
    on.exit(close(nested), add = TRUE)
    return(readRDS(nested))
  }

  on.exit(close(outer), add = TRUE)
  readRDS(outer)
}

inspect_seurat <- function(object) {
  assay_objects <- safe_slot(object, "assays", list())
  assays <- names(assay_objects)
  active_assay <- safe_slot(object, "active.assay", "")
  assay_details <- lapply(assays, function(name) {
    assay <- assay_objects[[name]]
    assay_slots <- if (isS4(assay)) slotNames(assay) else character()
    layer_objects <- safe_slot(assay, "layers", list())
    layer_names <- names(layer_objects)
    legacy_names <- intersect(c("counts", "data", "scale.data"), assay_slots)
    available_legacy <- legacy_names[vapply(legacy_names, function(slot_name) {
      value <- safe_slot(assay, slot_name)
      !is.null(value) && length(value) > 0
    }, logical(1))]
    component_dimensions <- list()
    for (slot_name in available_legacy) {
      component_dimensions[[slot_name]] <- as_dims(safe_slot(assay, slot_name))
    }
    for (layer_name in layer_names) {
      component_dimensions[[layer_name]] <- as_dims(layer_objects[[layer_name]])
    }
    assay_dimensions <- NULL
    if (length(component_dimensions) > 0) {
      assay_dimensions <- component_dimensions[[1]]
    }
    list(
      name = name,
      dimensions = assay_dimensions,
      layers = unname(layer_names),
      populated_legacy_slots = unname(available_legacy),
      slots = unname(assay_slots),
      component_dimensions = component_dimensions
    )
  })
  names(assay_details) <- assays
  metadata <- safe_slot(object, "meta.data", data.frame())
  metadata_columns <- colnames(metadata)
  cell_barcode_count <- length(rownames(metadata))
  active_ident <- safe_slot(object, "active.ident", factor())
  identities <- levels(active_ident)
  reductions <- names(safe_slot(object, "reductions", list()))
  seurat_version <- if (requireNamespace("Seurat", quietly = TRUE)) {
    as.character(utils::packageVersion("Seurat"))
  } else {
    NA_character_
  }
  seurat_object_version <- tryCatch(
    as.character(utils::packageVersion("SeuratObject")),
    error = function(e) NA_character_
  )
  list(
    seurat_version = seurat_version,
    seurat_object_version = seurat_object_version,
    number_of_cells = if (nrow(metadata) > 0) nrow(metadata) else if (length(assay_details) > 0 && !is.null(assay_details[[1]]$dimensions)) assay_details[[1]]$dimensions[[2]] else NA_integer_,
    number_of_features = if (length(assay_details) > 0 && !is.null(assay_details[[1]]$dimensions)) assay_details[[1]]$dimensions[[1]] else NA_integer_,
    assay_names = unname(assays),
    active_assay = active_assay,
    assays = assay_details,
    metadata_column_names = unname(metadata_columns),
    cell_barcode_count = cell_barcode_count,
    metadata_summary = summarize_metadata(metadata),
    dimensional_reductions = unname(reductions),
    identity_classes = unname(identities)
  )
}

inspect_sce <- function(object) {
  assays <- tryCatch(SummarizedExperiment::assayNames(object), error = function(e) character())
  assay_details <- lapply(assays, function(name) {
    list(name = name, dimensions = as_dims(SummarizedExperiment::assay(object, name)))
  })
  names(assay_details) <- assays
  metadata <- tryCatch(
    as.data.frame(SummarizedExperiment::colData(object)),
    error = function(e) data.frame()
  )
  list(
    number_of_cells = tryCatch(ncol(object), error = function(e) NA_integer_),
    number_of_features = tryCatch(nrow(object), error = function(e) NA_integer_),
    assay_names = unname(assays),
    assays = assay_details,
    metadata_column_names = unname(colnames(metadata)),
    metadata_summary = summarize_metadata(metadata),
    dimensional_reductions = tryCatch(
      unname(SingleCellExperiment::reducedDimNames(object)),
      error = function(e) character()
    )
  )
}

object <- read_object(input_path)
classes <- class(object)
is_seurat <- inherits(object, "Seurat")
is_sce <- inherits(object, "SingleCellExperiment")
details <- if (is_seurat) {
  inspect_seurat(object)
} else if (is_sce) {
  inspect_sce(object)
} else if (is.data.frame(object) || is.matrix(object)) {
  list(
    dimensions = as_dims(object),
    column_names = unname(colnames(object)),
    metadata_summary = if (is.data.frame(object)) summarize_metadata(object) else list()
  )
} else if (is.list(object)) {
  list(element_names = unname(names(object)), length = length(object))
} else {
  list(dimensions = as_dims(object))
}

assay_names <- tolower(or_default(details$assay_names, character()))
metadata_names <- tolower(
  or_default(details$metadata_column_names, or_default(details$column_names, character()))
)
has_pattern <- function(values, pattern) any(grepl(pattern, values, perl = TRUE))
has_cell_barcodes <- if (is_seurat) {
  !is.null(details$cell_barcode_count) &&
    details$cell_barcode_count > 0 &&
    details$cell_barcode_count == details$number_of_cells
} else {
  tryCatch(
    (is_sce || is.matrix(object)) &&
      ncol(object) > 0 && length(colnames(object)) == ncol(object),
    error = function(e) FALSE
  )
}

cite_seq_components <- list(
  rna_assay = has_pattern(assay_names, "(^|[^a-z])rna($|[^a-z])|gene expression"),
  adt_or_antibody_assay = has_pattern(assay_names, "adt|antibody|protein"),
  cell_barcodes = has_cell_barcodes,
  sample_or_fraction_metadata = has_pattern(metadata_names, "sample|fraction|orig\\.ident|donor|condition"),
  cluster_annotations = has_pattern(metadata_names, "cluster|seurat_clusters|cell.?type|annotation")
)

metadata_summary <- or_default(details$metadata_summary, list())
details$metadata_summary <- NULL

inventory <- list(
  filename = basename(input_path),
  r_class = unname(classes),
  dimensions = as_dims(object),
  approximate_object_size_bytes = as.numeric(object.size(object)),
  object_type = if (is_seurat) "Seurat" else if (is_sce) "SingleCellExperiment" else if (is.data.frame(object)) "data.frame" else if (is.matrix(object)) "matrix" else if (is.list(object)) "list" else "other",
  details = details,
  metadata_summary = metadata_summary,
  cite_seq_components = cite_seq_components,
  matrices_exported = FALSE,
  biological_analysis_performed = FALSE
)

jsonlite::write_json(inventory, output_path, auto_unbox = TRUE, pretty = TRUE, null = "null", na = "null")
