#!/usr/bin/env Rscript

suppressPackageStartupMessages({
  library(ggplot2)
  library(patchwork)
})

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2) {
  stop("usage: e2f7_report_figures.R <validation_dir> <output_dir>")
}

validation_dir <- args[[1]]
output_dir <- args[[2]]
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)

read_result <- function(name) {
  read.csv(file.path(validation_dir, name), check.names = FALSE)
}

save_figure <- function(plot, stem, width, height) {
  ggsave(file.path(output_dir, paste0(stem, ".png")), plot,
         width = width, height = height, dpi = 300, bg = "white")
  ggsave(file.path(output_dir, paste0(stem, ".pdf")), plot,
         width = width, height = height, device = cairo_pdf, bg = "white")
}

theme_report <- function(base_size = 9) {
  theme_classic(base_size = base_size) +
    theme(
      plot.title = element_text(face = "bold", size = base_size + 2),
      plot.subtitle = element_text(size = base_size),
      plot.caption = element_text(size = base_size - 1, hjust = 0),
      strip.background = element_blank(),
      strip.text = element_text(face = "bold"),
      legend.position = "bottom"
    )
}

de <- read_result("E2F7_DE_all.csv")
program <- read_result("E2F7_replication_program.csv")
binding <- read_result("E2F7_target_locus_binding.csv")
enrichment <- read_result("E2F7_multimodal_enrichment.csv")
trajectories <- read_result("E2F7_phase_trajectories.csv")
metrics <- read_result("E2F7_phase_metrics.csv")

target_genes <- c(
  "Mcm2", "Mcm3", "Mcm4", "Mcm5", "Mcm6", "Mcm7", "Mcm10",
  "Cdc45", "Gins2", "Gins4", "Pcna", "Cdt1", "Orc1"
)
targets <- de[de$gene %in% target_genes, ]
targets$gene <- factor(targets$gene, levels = targets$gene[order(targets$logFC)])
targets$significant <- factor(ifelse(targets$FDR < 0.05, "Yes", "No"),
                              levels = c("Yes", "No"))

p1a <- ggplot(targets, aes(logFC, gene)) +
  geom_vline(xintercept = 0, colour = "grey75", linewidth = 0.4) +
  geom_point(aes(fill = significant), shape = 21, size = 2.8, colour = "grey20") +
  scale_fill_manual(values = c(Yes = "#D55E00", No = "white")) +
  labs(x = "E2f7 KO vs WT log2 fold-change", y = NULL, fill = "FDR < 0.05") +
  theme_report()

replicate_values <- data.frame(
  library = rep(c("WT_A", "WT_B", "KO_A", "KO_B"), each = 2),
  gene = rep(c("Mcm5", "Gins2"), 4),
  CPM = c(as.matrix(de[match(c("Mcm5", "Gins2"), de$gene),
                       c("WT_A_CPM", "WT_B_CPM", "KO_A_CPM", "KO_B_CPM")]))
)
replicate_values$genotype <- ifelse(grepl("^WT", replicate_values$library), "WT", "KO")
p1b <- ggplot(replicate_values, aes(genotype, CPM, colour = genotype)) +
  geom_point(position = position_jitter(width = 0.07, height = 0), size = 2.5) +
  facet_wrap(~gene, scales = "free_y") +
  scale_colour_manual(values = c(WT = "grey35", KO = "#D55E00")) +
  labs(x = NULL, y = "TMM-normalized CPM") +
  theme_report() +
  theme(legend.position = "none")

program_label <- sprintf(
  "GO:0006260 DNA replication: %s (cameraPR P = %.2g)\nSigned statistic = sign(logFC) × sqrt(edgeR QL F); n = 2 libraries/genotype.",
  tolower(program$direction[[1]]), program$PValue[[1]]
)
fig1 <- p1a + p1b +
  plot_layout(widths = c(1.45, 1)) +
  plot_annotation(
    title = "E2f7 loss is associated with a higher replication-gene program",
    caption = program_label,
    theme = theme(plot.title = element_text(face = "bold", size = 12),
                  plot.caption = element_text(size = 8, hjust = 0))
  )
save_figure(fig1, "E2F7_1_transcriptional_program_report", 7.5, 4.2)

integrated <- merge(targets, binding, by = "gene", all.x = TRUE)
integrated$gene <- factor(integrated$gene,
                          levels = integrated$gene[order(integrated$logFC)])
integrated$binding_evidence <- ifelse(
  integrated$consensus_promoter, "Replicated promoter peak",
  ifelse(integrated$union_promoter, "One-replicate promoter peak", "No promoter peak")
)
integrated$binding_evidence <- factor(
  integrated$binding_evidence,
  levels = c("Replicated promoter peak", "One-replicate promoter peak", "No promoter peak")
)
consensus <- enrichment[enrichment$peak_rule == "consensus_promoter", ][1, ]
p2 <- ggplot(integrated, aes(logFC, gene)) +
  geom_vline(xintercept = 0, colour = "grey75", linewidth = 0.4) +
  geom_point(aes(shape = binding_evidence, fill = binding_evidence),
             size = 3, colour = "grey20", stroke = 0.8) +
  scale_shape_manual(
    values = c("Replicated promoter peak" = 21,
               "One-replicate promoter peak" = 24,
               "No promoter peak" = 4)
  ) +
  scale_fill_manual(
    values = c("Replicated promoter peak" = "#0072B2",
               "One-replicate promoter peak" = "white",
               "No promoter peak" = "white")
  ) +
  labs(
    title = "Expression and E2F7 CUT&RUN evidence converge",
    subtitle = sprintf(
      "Consensus promoter binding vs upregulated genes: OR %.1f (Fisher P = %.2g)",
      consensus$odds_ratio, consensus$fisher_p
    ),
    x = "E2f7 KO vs WT log2 fold-change", y = NULL,
    shape = NULL, fill = NULL,
    caption = "Binding requires a replicated promoter peak (TSS ±3 kb); expression uses biological-library pseudobulk.\nAssociation does not by itself establish direct causal repression."
  ) +
  theme_report() +
  guides(fill = "none") +
  theme(legend.margin = margin(t = -3))
save_figure(p2, "E2F7_2_expression_cutrun_report", 6.4, 5.2)

phase <- trajectories[trajectories$scope == "genotype", ]
phase$group <- factor(phase$group, levels = c("WT", "KO"))
genotype_metrics <- metrics[metrics$scope == "genotype", ]
metric_text <- paste(vapply(c("WT", "KO"), function(group) {
  row <- genotype_metrics[genotype_metrics$group == group, ][1, ]
  sprintf("%s: S peak %.3f, G2/M peak %.3f, overlap AUC %.3f",
          group, row$S_peak, row$G2M_peak, row$overlap_AUC)
}, character(1)), collapse = "   |   ")
p3 <- ggplot(phase, aes(pseudotime, fit, colour = score, fill = score)) +
  geom_hline(yintercept = 0, colour = "grey85", linewidth = 0.35) +
  geom_ribbon(aes(ymin = lower, ymax = upper), alpha = 0.13, colour = NA) +
  geom_line(linewidth = 0.9) +
  facet_wrap(~group, nrow = 1) +
  scale_colour_manual(values = c(S_score = "#0072B2", G2M_score = "#D55E00"),
                      labels = c(S_score = "S-like", G2M_score = "G2/M-like")) +
  scale_fill_manual(values = c(S_score = "#0072B2", G2M_score = "#D55E00"),
                    labels = c(S_score = "S-like", G2M_score = "G2/M-like")) +
  labs(
    title = "WT and E2f7 KO differ in S-like/G2M-like trajectory overlap",
    x = "Scaled deposited pseudotime", y = "Independent program score",
    colour = NULL, fill = NULL,
    caption = paste0(metric_text,
      "\nDescriptive cell-level GAM trajectories; inference is limited by n = 2 biological libraries/genotype.")
  ) +
  theme_report()
save_figure(p3, "E2F7_3_phase_overlap_report", 7.2, 4.2)

cat("E2F7 report figures written to", normalizePath(output_dir), "\n")
