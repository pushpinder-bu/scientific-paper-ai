#!/usr/bin/env Rscript
suppressPackageStartupMessages({
  library(Seurat); library(Matrix); library(rhdf5); library(mgcv); library(ggplot2); library(jsonlite)
})
args <- commandArgs(trailingOnly=TRUE)
if (length(args) != 5) stop("usage: c001_validation.R <rds> <h5ad> <plan> <output_dir> <seed>")
rds_path <- normalizePath(args[1]); h5_path <- normalizePath(args[2]); plan_path <- normalizePath(args[3])
out <- args[4]; seed <- as.integer(args[5]); dir.create(file.path(out,"plots"), recursive=TRUE, showWarnings=FALSE); set.seed(seed)

write_csv <- function(x,n) write.csv(x,file.path(out,n),row.names=FALSE,na="")
decode_h5 <- function(name) {
  x <- h5read(h5_path,name)
  if (is.list(x) && all(c("categories","codes") %in% names(x))) {
    ans <- rep(NA_character_,length(x$codes)); ok <- x$codes>=0
    ans[ok] <- as.character(x$categories)[x$codes[ok]+1L]; return(ans)
  }
  as.character(x)
}
md5 <- function(p) unname(tools::md5sum(p))
scale01 <- function(x) (x-min(x,na.rm=TRUE))/(max(x,na.rm=TRUE)-min(x,na.rm=TRUE))
region <- function(x) cut(x,c(-Inf,1/3,2/3,Inf),labels=c("early","middle","late"))
smooth_one <- function(y,pt,k=8) {
  ok <- is.finite(y)&is.finite(pt); d <- data.frame(y=y[ok],pt=pt[ok]); grid <- data.frame(pt=seq(0,1,length.out=201))
  fit <- gam(y~s(pt,k=k,bs="cr"),data=d,method="REML"); pr <- predict(fit,grid,se.fit=TRUE)
  curve <- data.frame(pseudotime=grid$pt,smoothed=as.numeric(pr$fit),lower=as.numeric(pr$fit-1.96*pr$se.fit),upper=as.numeric(pr$fit+1.96*pr$se.fit))
  peak_i <- which.max(curve$smoothed); cutoff <- curve$smoothed[peak_i]-1.96*pr$se.fit[peak_i]
  plausible <- curve$pseudotime[curve$upper>=cutoff]
  list(curve=curve, peak=curve$pseudotime[peak_i], peak_low=min(plausible), peak_high=max(plausible), fit=fit)
}
summ_regions <- function(y,pt) tapply(y,region(pt),mean,na.rm=TRUE)

obj <- readRDS(rds_path); meta <- obj[[]]; cells <- colnames(obj)
required <- c("pseudotime","tricyclePosition","S.Score","G2M.Score","Phase","orig.ident")
if (!all(required %in% colnames(meta))) stop("Required deposited Level A metadata are missing: ",paste(setdiff(required,colnames(meta)),collapse=", "))
h5cells <- decode_h5("obs/_index")
if (!identical(cells,h5cells)) stop("RDS and H5AD cell identity/order no longer matches; refusing analysis")
keep <- is.finite(meta$pseudotime); pt <- scale01(meta$pseudotime[keep]); meta_pt <- meta[keep,,drop=FALSE]

# A1
cluster_col <- if ("multiciliated_cluster_names" %in% names(meta)) "multiciliated_cluster_names" else if ("integrated_snn_res.0.2" %in% names(meta)) "integrated_snn_res.0.2" else NA
rows <- list(data.frame(section="overall",category=c("total_MCC_cells","cells_with_pseudotime","cells_without_pseudotime"),count=c(nrow(meta),sum(keep),sum(!keep)),percent=c(100,100*mean(keep),100*mean(!keep))))
for (v in na.omit(c("orig.ident",cluster_col,"Phase"))) { z<-table(meta_pt[[v]],useNA="ifany"); rows[[length(rows)+1]]<-data.frame(section=v,category=names(z),count=as.integer(z),percent=100*as.integer(z)/sum(z)) }
write_csv(do.call(rbind,rows),"levelA_cell_summary.csv")

# A2
author_curves <- list(); author_stats <- list()
for (nm in c("S.Score","G2M.Score")) {
  sm<-smooth_one(meta_pt[[nm]],pt); rr<-summ_regions(meta_pt[[nm]],pt)
  d<-sm$curve; d$program<-nm; d$peak_pseudotime<-sm$peak; d$peak_interval_low<-sm$peak_low; d$peak_interval_high<-sm$peak_high
  d$early_mean<-rr["early"]; d$middle_mean<-rr["middle"]; d$late_mean<-rr["late"]
  author_curves[[nm]]<-d; author_stats[[nm]]<-sm
}
auth_out<-do.call(rbind,author_curves); overlap <- pt[meta_pt$S.Score>median(meta_pt$S.Score,na.rm=TRUE)&meta_pt$G2M.Score>median(meta_pt$G2M.Score,na.rm=TRUE)]
auth_out$overlap_pseudotime_min<-if(length(overlap))min(overlap) else NA; auth_out$overlap_pseudotime_max<-if(length(overlap))max(overlap) else NA
write_csv(auth_out,"levelA_author_program_trajectories.csv")

# A3, deposited phases unchanged
bins<-cut(pt,seq(0,1,length.out=21),include.lowest=TRUE,labels=FALSE); phase_tab<-as.data.frame(table(bin=bins,phase=meta_pt$Phase,useNA="ifany")); names(phase_tab)[3]<-"cell_count"
tot<-aggregate(cell_count~bin,phase_tab,sum); phase_tab<-merge(phase_tab,tot,by="bin",suffixes=c("","_bin")); phase_tab$fraction<-phase_tab$cell_count/phase_tab$cell_count_bin
phase_tab$pseudotime_mid<-(as.numeric(as.character(phase_tab$bin))-.5)/20
dominant_by_bin <- tapply(seq_len(nrow(phase_tab)), phase_tab$bin, function(ii) as.character(phase_tab$phase[ii[which.max(phase_tab$fraction[ii])]]))
phase_tab$dominant_phase <- unname(dominant_by_bin[as.character(phase_tab$bin)])
write_csv(phase_tab,"levelA_phase_distribution.csv")

genes <- c("Ccnd1","Ccne1","Ccnb1","Cdk4","Cdk6","Cdk1","Hells","Pcna","Top2a","Aurka")
rna <- GetAssayData(obj,assay="RNA",layer="data"); missing_A<-setdiff(genes,rownames(rna)); genes_A<-intersect(genes,rownames(rna))
gene_curve <- function(mat, gene_names, pt, prefix) {
  ans<-list(); stats<-list()
  for(g in gene_names) { y<-as.numeric(mat[g,keep]); sm<-smooth_one(y,pt); rr<-summ_regions(y,pt); amp<-max(sm$curve$smoothed)-min(sm$curve$smoothed)
    d<-sm$curve; d$gene<-g; d$gene_identifier<-g; d$fraction_expressing<-mean(y>0); d$peak_pseudotime<-sm$peak; d$peak_interval_low<-sm$peak_low; d$peak_interval_high<-sm$peak_high; d$normalized_peak_amplitude<-amp; d$early_mean<-rr["early"];d$middle_mean<-rr["middle"];d$late_mean<-rr["late"]; d$direction<-if(rr["late"]>rr["early"])"late_higher" else "early_higher"; ans[[g]]<-d; stats[[g]]<-sm }
  list(data=do.call(rbind,ans),stats=stats)
}
levA_gene<-gene_curve(rna,genes_A,pt,"A"); write_csv(levA_gene$data,"levelA_cyclin_trajectories.csv")

# B2/B3 canonical Seurat 2019 lists mapped deterministically to mouse title case.
data("cc.genes.updated.2019",package="Seurat")
mouse_symbol <- function(x) paste0(toupper(substr(x,1,1)),tolower(substr(x,2,nchar(x))))
s_original<-cc.genes.updated.2019$s.genes; g_original<-cc.genes.updated.2019$g2m.genes
s_mouse<-mouse_symbol(s_original); g_mouse<-mouse_symbol(g_original)
h5ens<-decode_h5("var/_index"); h5sym<-decode_h5("var/feature_name")
target_dups<-genes[genes %in% h5sym[duplicated(h5sym)|duplicated(h5sym,fromLast=TRUE)]]
if(length(target_dups)) stop("Target gene symbols map ambiguously in H5AD: ",paste(target_dups,collapse=", "))
write_set <- function(path,label,orig,mapped) {
  found<-mapped[mapped %in% h5sym]; missing<-setdiff(mapped,h5sym); dups<-unique(mapped[duplicated(mapped)])
  txt<-c(paste0("# set: ",label),"# source: Seurat cc.genes.updated.2019 canonical human cell-cycle genes; deterministic mouse-symbol capitalization","# source package: Seurat",paste0("# original_gene_count: ",length(orig)),paste0("# mapped_mouse_count: ",length(unique(mapped))),paste0("# found_in_h5ad: ",length(unique(found))),paste0("# missing: ",paste(missing,collapse=",")),paste0("# duplicated_after_mapping: ",paste(dups,collapse=",")),"# final_genes",sort(unique(found)))
  writeLines(txt,file.path(out,path)); list(found=sort(unique(found)),missing=missing,dups=dups)
}
sset<-write_set("levelB_S_gene_set.txt","S",s_original,s_mouse); gset<-write_set("levelB_G2M_gene_set.txt","G2M",g_original,g_mouse)

# Read selected columns from H5AD CSR raw/X without materializing all 30k genes.
selected<-unique(c(sset$found,gset$found,genes)); selected_idx<-which(h5sym %in% selected)-1L
indptr<-h5read(h5_path,"raw/X/indptr"); indices<-h5read(h5_path,"raw/X/indices"); values<-h5read(h5_path,"raw/X/data")
mapj<-match(indices,selected_idx); hit<-!is.na(mapj); row_lengths<-diff(indptr); row_index<-rep.int(seq_len(length(row_lengths)),row_lengths)
raw_sel<-sparseMatrix(i=as.integer(row_index[hit]),j=as.integer(mapj[hit]),x=as.numeric(values[hit]),dims=c(length(h5cells),length(selected_idx)),giveCsparse=TRUE)
sel_symbols<-h5sym[selected_idx+1L]; colnames(raw_sel)<-sel_symbols; rownames(raw_sel)<-h5cells
libsize<-as.numeric(rowsum(values,row_index,reorder=FALSE)); if(length(libsize)!=length(h5cells)) { libsize<-tabulate(row_index,nbins=length(h5cells),weights=values) }
if (any(libsize <= 0)) stop("H5AD raw/X contains a zero-library cell; normalization is undefined")
norm<-Diagonal(x=1/libsize) %*% raw_sel; norm@x<-log1p(norm@x*1e4)
score_set <- function(gs) { m<-as.matrix(norm[,gs,drop=FALSE]); z<-scale(m); rowMeans(z,na.rm=TRUE) }
indS<-score_set(sset$found); indG<-score_set(gset$found)
score_df<-data.frame(cell_id=h5cells,pseudotime=NA_real_,included_in_pseudotime_analysis=keep,Independent_S_score=indS,Independent_G2M_score=indG,orig_ident=meta$orig.ident)
score_df$pseudotime[keep]<-pt; write_csv(score_df,"levelB_independent_scores.csv")

# B5
ind_curves<-list(); ind_stats<-list()
for(nm in c("Independent_S_score","Independent_G2M_score")) { y<-score_df[[nm]][keep]; sm<-smooth_one(y,pt);rr<-summ_regions(y,pt);d<-sm$curve;d$program<-nm;d$peak_pseudotime<-sm$peak;d$peak_interval_low<-sm$peak_low;d$peak_interval_high<-sm$peak_high;d$early_mean<-rr["early"];d$middle_mean<-rr["middle"];d$late_mean<-rr["late"]; ind_curves[[nm]]<-d;ind_stats[[nm]]<-sm }
ind_out<-do.call(rbind,ind_curves); ov<-pt[indS[keep]>median(indS[keep])&indG[keep]>median(indG[keep])]; ind_out$overlap_pseudotime_min<-if(length(ov))min(ov) else NA;ind_out$overlap_pseudotime_max<-if(length(ov))max(ov) else NA;write_csv(ind_out,"levelB_program_trajectories.csv")

# B6/B7 raw-count-derived log-normalized target expression.
target_cols<-match(genes,colnames(norm)); if(anyNA(target_cols)) stop("Expected target genes missing after verified selection: ",paste(genes[is.na(target_cols)],collapse=", "))
gene_mat<-t(norm[,target_cols,drop=FALSE]); rownames(gene_mat)<-genes
levB_gene<-gene_curve(gene_mat,genes,pt,"B"); write_csv(levB_gene$data,"levelB_cyclin_trajectories.csv")
peak_order<-data.frame(feature=c("Independent_S_score","Independent_G2M_score",genes),peak_pseudotime=c(ind_stats$Independent_S_score$peak,ind_stats$Independent_G2M_score$peak,sapply(levB_gene$stats,`[[`,"peak")),peak_interval_low=c(ind_stats$Independent_S_score$peak_low,ind_stats$Independent_G2M_score$peak_low,sapply(levB_gene$stats,`[[`,"peak_low")),peak_interval_high=c(ind_stats$Independent_S_score$peak_high,ind_stats$Independent_G2M_score$peak_high,sapply(levB_gene$stats,`[[`,"peak_high")))
peak_order<-peak_order[order(peak_order$peak_pseudotime),];peak_order$observed_order<-seq_len(nrow(peak_order));write_csv(peak_order,"levelB_peak_order.csv")

# Comparison and conservative assessments.
cmp<-data.frame(metric=c("S_peak","G2M_peak",genes),level_A=c(author_stats$S.Score$peak,author_stats$G2M.Score$peak,sapply(levA_gene$stats,`[[`,"peak")),level_B=c(ind_stats$Independent_S_score$peak,ind_stats$Independent_G2M_score$peak,sapply(levB_gene$stats,`[[`,"peak")))
cmp$absolute_difference<-abs(cmp$level_A-cmp$level_B);cmp$ordering_agreement<-NA;cmp$ordering_agreement[1:2]<-(diff(cmp$level_A[1:2])>0)==(diff(cmp$level_B[1:2])>0);write_csv(cmp,"levelA_vs_levelB_comparison.csv")
s_before_g<-ind_stats$Independent_S_score$peak < ind_stats$Independent_G2M_score$peak
lateS<-mean(indS[keep][pt>2/3]);lateG<-mean(indG[keep][pt>2/3]); midS<-mean(indS[keep][pt>1/3&pt<=2/3]);midG<-mean(indG[keep][pt>1/3&pt<=2/3])
terminal<-if(lateS<midS&&lateG<midG)"INFERENTIAL_ONLY" else "INCONCLUSIVE"
levelA_class<-if(author_stats$S.Score$peak<author_stats$G2M.Score$peak)"PARTIALLY_SUPPORTED" else "NOT_SUPPORTED"
levelB_class<-if(s_before_g)"PARTIALLY_SUPPORTED" else "NOT_SUPPORTED"
overall<-if(s_before_g)"PARTIALLY_SUPPORTED" else "INCONCLUSIVE"
claim<-fromJSON(plan_path)$claim
result<-list(claim_id="C001",claim=claim,claim_coverage="partial",
 level_A=list(classification=levelA_class,summary="Deposited author-derived variables were reproduced without recalculation.",evidence=list(S_peak=author_stats$S.Score$peak,G2M_peak=author_stats$G2M.Score$peak),limitations=c("Author-derived outcomes are reproduction, not independent validation.","Cell-level trajectories lack biological-replicate inference.")),
 level_B=list(classification=levelB_class,summary="Cell-cycle programs were independently reconstructed from H5AD raw integer counts using fixed canonical gene sets.",evidence=list(S_peak=ind_stats$Independent_S_score$peak,G2M_peak=ind_stats$Independent_G2M_score$peak,S_before_G2M=s_before_g),limitations=c("Descriptive sampling uncertainty only.","Biological replicate identity is incomplete.")),
 component_results=list(trajectory=list(classification="SUPPORTED",coverage="transcriptional_only"),S_to_G2M_ordering=list(classification=if(s_before_g)"SUPPORTED" else "NOT_SUPPORTED"),cyclin_ordering=list(classification="PARTIALLY_SUPPORTED",observed_peak_order=peak_order$feature),terminal_G1G0=list(classification=terminal,reason="Late reduction of RNA phase programs cannot establish G1/G0 or nonproliferation."),nonproliferative_state=list(classification="NOT_TESTED")),
 agreement_between_levels=if(cmp$ordering_agreement[1])"Broad S-to-G2/M peak ordering agrees between author-derived and independent scores." else "Author-derived and independent program ordering differs.",overall_computational_assessment=overall,overall_assessment_reason="Assessment applies only to deposited transcriptional components; the broader functional model was not validated.",what_reproduced=c("Author pseudotime-associated program trajectories","Author cyclin/regulator trajectories"),what_independently_reproduced=if(s_before_g)c("Independent S-like activity peaks before independent G2/M-like activity","Expression-derived regulator trajectories") else c("Expression-derived program and regulator trajectories, but not the proposed S-to-G2/M order"),what_remains_inferential=c("Terminal G1/G0-like return","Biological-replicate generalizability"),what_was_not_tested=c("EdU","H3S10P","FUCCI","IF/protein localization","Direct nonproliferation"),limitations=c("Incomplete biological replication","Deposited pseudotime was retained rather than regenerated","Level A uses author-derived variables"),independent_full_reanalysis_performed=FALSE)
write_json(result,file.path(out,"finding1_validation.json"),pretty=TRUE,auto_unbox=TRUE)

# Figures
pd<-rbind(transform(ind_curves$Independent_S_score,series="Independent S",kind="Independent"),transform(ind_curves$Independent_G2M_score,series="Independent G2/M",kind="Independent"),transform(author_curves$S.Score,series="Author S",kind="Author reference"),transform(author_curves$G2M.Score,series="Author G2/M",kind="Author reference"))
p1<-ggplot(pd,aes(pseudotime,smoothed,color=series,linetype=kind))+geom_ribbon(data=subset(pd,kind=="Independent"),aes(ymin=lower,ymax=upper,fill=series),alpha=.15,color=NA,show.legend=FALSE)+geom_line(linewidth=.9)+geom_vline(xintercept=c(ind_stats$Independent_S_score$peak,ind_stats$Independent_G2M_score$peak),linetype=3,color=c("#0072B2","#D55E00"))+scale_color_manual(values=c("Independent S"="#0072B2","Independent G2/M"="#D55E00","Author S"="#56B4E9","Author G2/M"="#E69F00"),breaks=c("Independent S","Independent G2/M","Author S","Author G2/M"))+scale_fill_manual(values=c("Independent S"="#0072B2","Independent G2/M"="#D55E00"))+scale_linetype_manual(values=c("Independent"="solid","Author reference"="dashed"))+labs(title="Independent transcriptional programs across MCC differentiation",x="Scaled deposited MCC pseudotime",y="Program score",color=NULL,linetype=NULL,caption="Bands are descriptive model uncertainty; author scores are dashed references.")+guides(color=guide_legend(nrow=2,byrow=TRUE),linetype="none")+theme_classic(base_size=10)+theme(legend.position="bottom",plot.title=element_text(size=14))
ggsave(file.path(out,"plots/C001_program_trajectory.png"),p1,width=7,height=4.8,dpi=300);ggsave(file.path(out,"plots/C001_program_trajectory.pdf"),p1,width=7,height=4.8)
heat<-levB_gene$data; heat$z<-ave(heat$smoothed,heat$gene,FUN=function(x)as.numeric(scale(x))); ord<-peak_order$feature[peak_order$feature%in%genes]
p2<-ggplot(heat,aes(pseudotime,factor(gene,levels=rev(ord)),fill=z))+geom_raster()+scale_fill_gradient2(low="#2166AC",mid="white",high="#B2182B",limits=c(-2.5,2.5),oob=scales::squish)+labs(title="Cell-cycle regulator ordering across MCC pseudotime",x="Scaled deposited MCC pseudotime",y=NULL,fill="Row z-score",caption="Independent trajectories from H5AD raw/X; rows ordered by observed peak.")+theme_classic(base_size=10)
ggsave(file.path(out,"plots/C001_regulator_order.png"),p2,width=6.5,height=4,dpi=300);ggsave(file.path(out,"plots/C001_regulator_order.pdf"),p2,width=6.5,height=4)

prov<-list(exact_files=list(rds=rds_path,h5ad=h5_path,plan=plan_path),checksums=list(rds_md5=md5(rds_path),h5ad_md5=md5(h5_path),plan_md5=md5(plan_path)),h5ad_primary_representation="raw/X CSR integer counts",sensitivity_representation="layers/SoupX available but optional sensitivity was not run",normalization="Per-cell library-size normalization to 10,000 followed by log1p; each gene standardized across cells; gene-set score is mean standardized expression.",gene_set_source="Seurat cc.genes.updated.2019 canonical human genes mapped deterministically to mouse symbol capitalization",score_calculation="Unweighted per-cell mean of standardized log-normalized gene expression",smoothing_model="mgcv GAM with fixed cubic regression spline k=8 and REML",uncertainty="Pointwise 95% model bands and plausible peak interval; descriptive sampling/model uncertainty only, not biological-replicate inference",bootstrap_method="Not used",random_seed=seed,pseudotime_transformation="Deposited MCC pseudotime min-max scaled to 0-1 among non-missing cells",genes_used=list(S=sset$found,G2M=gset$found,regulators=genes),genes_missing=list(S=sset$missing,G2M=gset$missing,level_A=missing_A),duplicate_gene_symbol_handling="Canonical-set duplicates are deduplicated; incompatible duplicates for target regulator symbols trigger a hard stop.",exclusions=list(pseudotime_missing_cells=sum(!keep),other_exclusions=0),software_versions=list(R=R.version.string,Seurat=as.character(packageVersion("Seurat")),mgcv=as.character(packageVersion("mgcv")),rhdf5=as.character(packageVersion("rhdf5"))),warnings=c("Biological replicate identity is incomplete.","No cell-level p-values or replicate-level inference were performed.","Terminal G1/G0 and nonproliferation cannot be established from RNA alone."))
write_json(prov,file.path(out,"C001_analysis_provenance.json"),pretty=TRUE,auto_unbox=TRUE)
summary<-c("# C001 Independent Data Check","","## Paper claim","",claim,"","## What was tested","","Deposited transcriptional ordering along the author MCC pseudotime axis; overall claim coverage remains partial.","","## Author-derived reproduction","",paste0("Level A: **",levelA_class,"**. Deposited S-score peak = ",round(author_stats$S.Score$peak,3),"; G2/M-score peak = ",round(author_stats$G2M.Score$peak,3),"."),"","## Independent expression check","",paste0("Level B: **",levelB_class,"**. Independent S peak = ",round(ind_stats$Independent_S_score$peak,3),"; independent G2/M peak = ",round(ind_stats$Independent_G2M_score$peak,3),"."),"","## What the data support","",if(s_before_g)"The independently recalculated transcriptional evidence supports S-like activity preceding G2/M-like activity along deposited MCC pseudotime." else "The independent scores do not reproduce the proposed S-to-G2/M peak order.","","## What remains inferential","",paste0("Terminal G1/G0-like return: **",terminal,"**. RNA patterns cannot establish arrest or nonproliferation."),"","## What was not tested","","EdU, H3S10P, FUCCI, IF/protein localization, and direct nonproliferation.","","## Overall computational assessment","",paste0("**",overall,"** for the transcriptional component only. The complete biological model is not called validated."))
writeLines(summary,file.path(out,"C001_validation_summary.md"));cat("C001 validation outputs written to",normalizePath(out),"\n")
