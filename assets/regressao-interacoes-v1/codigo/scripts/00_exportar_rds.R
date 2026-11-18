# Exporta os conjuntos e as partições dos autores do RSRF (rsrf-code-paper 55cba65,
# data_examples_nestedcv/) para CSV, sem alterar valores. Uso: Rscript scripts/00_exportar_rds.R
suppressPackageStartupMessages(library(jsonlite))
src <- "fontes/rsrf-code-paper/data_examples_nestedcv"
old <- "fontes/rsrf-code-paper/real_data_examples_code/datasets"
out <- "data/raw/autores_rsrf"; dir.create(out, recursive = TRUE, showWarnings = FALSE)
ids <- c(concrete = "concrete", airfoil = "airfoil", abalone = "abalone_enc", robot = "robot", california = "chd")
meta <- list()
for (nm in names(ids)) {
  x <- readRDS(file.path(src, "datasets", sprintf("dataset_%s.RDS", ids[[nm]])))
  d <- x$dataset; rownames(d) <- NULL
  write.csv(d, file.path(out, sprintf("%s.csv", nm)), row.names = FALSE)
  folds <- list()
  for (r in 1:2) {
    f <- readRDS(file.path(src, "folds", sprintf("folds_cv_%s_round%d.RDS", ids[[nm]], r)))
    folds[[r]] <- list(seed = f$seed, nfolds_outer = f$nfolds_outer, nfolds_inner = f$nfolds_inner,
                       outer = lapply(f$outer_folds, as.integer))
  }
  write_json(folds, file.path(out, sprintf("%s_folds_autores.json", nm)), auto_unbox = TRUE)
  meta[[nm]] <- list(arquivo = sprintf("dataset_%s.RDS", ids[[nm]]), n = nrow(d), colunas = names(d),
                     resposta = x$response, num_covariable = x$num_covariable,
                     md5_rds = unname(tools::md5sum(file.path(src, "datasets", sprintf("dataset_%s.RDS", ids[[nm]])))))
}
# versões antigas (real_data_examples_code), só para comparação
olds <- c(concrete = "concrete", airfoil = "airfoil", abalone = "abalone_all", robot = "robot", california = "california_housing_div")
for (nm in names(olds)) {
  x <- readRDS(file.path(old, sprintf("dataset_%s.RDS", olds[[nm]]))); d <- x$dataset; rownames(d) <- NULL
  write.csv(d, file.path(out, sprintf("%s_versao_antiga.csv", nm)), row.names = FALSE)
  meta[[nm]]$versao_antiga <- list(arquivo = sprintf("dataset_%s.RDS", olds[[nm]]), n = nrow(d), colunas = names(d), resposta = x$response)
}
write_json(meta, file.path(out, "metadados_rds.json"), auto_unbox = TRUE, pretty = TRUE)
cat("ok\n")
