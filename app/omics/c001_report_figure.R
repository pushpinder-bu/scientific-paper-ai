#!/usr/bin/env Rscript
suppressPackageStartupMessages(library(ggplot2))
a <- commandArgs(trailingOnly=TRUE)
if (length(a)!=3) stop("usage: c001_report_figure.R <levelA.csv> <levelB.csv> <output-prefix>")
A<-read.csv(a[1],check.names=FALSE); B<-read.csv(a[2],check.names=FALSE); prefix<-a[3]
pick<-function(d,nm,label){x<-d[d$program==nm,];data.frame(panel=label,pseudotime=x$pseudotime,score=x$smoothed,lower=x$lower,upper=x$upper,program=if(grepl("G2M",nm))"G2/M-like" else "S-like",peak=x$peak_pseudotime[1])}
d<-rbind(pick(B,"Independent_S_score","A  Independent reconstruction"),pick(B,"Independent_G2M_score","A  Independent reconstruction"),pick(A,"S.Score","B  Author-derived reproduction"),pick(A,"G2M.Score","B  Author-derived reproduction"))
expected<-c("Independent_S_score"=.27,"Independent_G2M_score"=.45,"S.Score"=.21,"G2M.Score"=.44)
actual<-c(B$peak_pseudotime[B$program=="Independent_S_score"][1],B$peak_pseudotime[B$program=="Independent_G2M_score"][1],A$peak_pseudotime[A$program=="S.Score"][1],A$peak_pseudotime[A$program=="G2M.Score"][1])
if(any(abs(actual-expected)>1e-9))stop("Saved peaks do not match finding1_validation.json expectations")
peaks<-unique(d[,c("panel","program","peak")]);peaks$label<-paste0(sub("-like","",peaks$program)," peak = ",sprintf("%.2f",peaks$peak))
p<-ggplot(d,aes(pseudotime,score,color=program,fill=program))+geom_ribbon(aes(ymin=lower,ymax=upper),alpha=.16,color=NA)+geom_line(linewidth=1)+geom_vline(data=peaks,aes(xintercept=peak,color=program),linetype=3,linewidth=.65,show.legend=FALSE)+geom_label(data=peaks,aes(x=peak,y=Inf,label=label,color=program),fill="white",label.size=0,vjust=1.25,hjust=ifelse(peaks$program=="S-like",1.05,-.05),size=3,show.legend=FALSE)+facet_wrap(~panel,nrow=1,scales="free_y")+scale_color_manual(values=c("S-like"="#0072B2","G2/M-like"="#D55E00"))+scale_fill_manual(values=c("S-like"="#0072B2","G2/M-like"="#D55E00"))+labs(x="Scaled deposited MCC pseudotime",y="Program score (panel-specific scale)",color=NULL,fill=NULL,caption="Independent and author-derived scores are shown on separate scales; comparison is based on temporal ordering rather than score magnitude.")+theme_classic(base_size=10)+theme(strip.background=element_blank(),strip.text=element_text(face="bold",size=11),legend.position="bottom",plot.caption=element_text(hjust=0,size=8.5),panel.spacing=grid::unit(1,"lines"))
ggsave(paste0(prefix,".png"),p,width=8.2,height=3.9,dpi=300);ggsave(paste0(prefix,".pdf"),p,width=8.2,height=3.9)
