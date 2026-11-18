# Adaptadores de regressão: média do treino, RF (ranger), IF (diversityForest), RSRF (simpleRSRF) e
# iRF (iRF 2.0.0). Configurações em configs/estudo.json; versões efetivas em cada info.json.
# X: matriz numérica com colunas c01..cNN (mapa para os nomes originais em configs/mapa_variaveis.json);
# y: resposta numérica nas unidades do arquivo dos autores (nenhuma transformação).
suppressPackageStartupMessages({ library(jsonlite); library(data.table) })
df_xy <- function(X, y = NULL) { d <- as.data.frame(X); if (!is.null(y)) d$y <- y; d }
agora <- function() proc.time()[["elapsed"]]
escrever <- function(df, p) fwrite(as.data.frame(df), p)

# ---------------- média do treino (referência constante)
ajustar_media <- function(X, y, cfg, semente) list(m = mean(y), info = list())
prever_media <- function(fit, Xn) rep(fit$m, nrow(Xn))

# ---------------- RF: ranger, como em Blum et al. (tabela 17): 500 árvores, min.node.size 5, bootstrap; mtry ajustado
ajustar_rf <- function(X, y, cfg, semente) {
  suppressPackageStartupMessages(library(ranger))
  fit <- ranger(dependent.variable.name = "y", data = df_xy(X, y), num.trees = cfg$num_trees, mtry = cfg$mtry,
                min.node.size = cfg$min_node_size, replace = cfg$replace, num.threads = 1, seed = semente, verbose = FALSE)
  list(fit = fit, info = list(num_trees = fit$num.trees, mtry = fit$mtry, min_node_size = fit$min.node.size,
                              replace = fit$replace, versao = as.character(packageVersion("ranger"))))
}
prever_rf <- function(fit, Xn) as.numeric(predict(fit$fit, data = df_xy(Xn), num.threads = 1)$predictions)

# Importância por permutação na validação (aumento do MSE), por VARIÁVEL ORIGINAL: colunas da mesma
# variável (indicadores do sexo no Abalone) são permutadas juntas, com a mesma permutação de linhas.
importancia_permutacao <- function(fit, Xval, yval, grupos, R, semente) {
  set.seed(semente)
  mse <- function(p) mean((yval - p)^2)
  base <- mse(prever_rf(fit, Xval))
  vars <- unique(grupos)
  imp <- vapply(vars, function(v) {
    cols <- which(grupos == v)
    mean(vapply(seq_len(R), function(r) {
      Xp <- Xval; o <- sample.int(nrow(Xp)); Xp[, cols] <- Xval[o, cols, drop = FALSE]; mse(prever_rf(fit, Xp)) - base
    }, 0.0))
  }, 0.0)
  data.frame(variavel = vars, aumento_mse = imp, mse_base = base)
}

# ---------------- IF: diversityForest::interactionfor (Hornung & Boulesteix 2022)
# Previsão como em Blum et al.: 500 árvores, min.node.size 5, bootstrap, importance = "none"; npairs ajustado.
ajustar_if <- function(X, y, cfg, semente) {
  suppressPackageStartupMessages(library(diversityForest))
  fit <- interactionfor(dependent.variable.name = "y", data = df_xy(X, y), importance = "none", num.trees = cfg$num_trees,
                        npairs = cfg$npairs, min.node.size = cfg$min_node_size, replace = cfg$replace,
                        num.threads = 1, seed = semente, verbose = FALSE)
  list(fit = fit, info = list(num_trees = fit$num.trees, npairs = fit$npairs, min_node_size = fit$min.node.size,
                              replace = fit$replace, versao = as.character(packageVersion("diversityForest"))))
}
prever_if <- function(fit, Xn) as.numeric(predict(fit$fit, data = df_xy(Xn), num.threads = 1, verbose = FALSE)$predictions)

# EIM: chamada SEPARADA de interactionfor com importance = "both" e o npairs selecionado. Floresta da EIM
# com os padrões do pacote: 20.000 árvores; n <= 1000: uma floresta de árvores completas; n > 1000:
# profundidade restrita (10, 7 ou 5) e uma segunda floresta (aqui com 500 árvores) só para previsão.
# Portanto a EIM NÃO vem da floresta usada na previsão da parte I.
extrair_if <- function(X, y, cfg, semente, saida) {
  suppressPackageStartupMessages(library(diversityForest))
  args <- list(dependent.variable.name = "y", data = df_xy(X, y), importance = "both", npairs = cfg$npairs,
               min.node.size = cfg$min_node_size, replace = cfg$replace, num.threads = 1, seed = semente, verbose = FALSE)
  if (nrow(X) > 1000) { args$num.trees <- cfg$num_trees; args$num.trees.eim.large.n <- cfg$num_trees_eim }
  else args$num.trees <- cfg$num_trees_eim
  f <- do.call(interactionfor, args)
  par <- function(v) if (is.null(v)) NULL else data.frame(rotulo = names(v), valor = as.numeric(v))
  for (nm in c("quant", "qual", "univ")) { d <- par(f[[paste0("eim.", nm)]]); if (!is.null(d)) escrever(d, file.path(saida, paste0("eim_", nm, ".csv"))) }
  n <- nrow(X)
  list(status = "ok", n_quant = length(f$eim.quant), n_qual = length(f$eim.qual), npairs = f$npairs,
       arvores_eim = if (n > 1000) cfg$num_trees_eim else f$num.trees,
       profundidade_eim = if (n <= 1000) "completa" else if (n <= 2000) 10 else if (n <= 5000) 7 else 5,
       floresta_distinta_da_previsao = TRUE)
}

# ---------------- RSRF: simpleRSRF 0.1.6 (versão do artigo), configuração da tabela 17 / ncv_rsrfnf.R
# (RSRF-NF: mtry_mode "nothingfixed", include_CART_CART, largura 30, profundidade 2, 100 árvores, nó mínimo 5,
# bootstrap; mtry_cart_cart = mtry_rsrf_step = m ajustado).
ajustar_rsrf <- function(X, y, cfg, semente) {
  suppressPackageStartupMessages(library(simpleRSRF))
  set.seed(semente)
  args <- list(formula = y ~ ., data = df_xy(X, y), num_threads = 1, randomization = TRUE, saveNodeInformation = FALSE,
               num_trees = cfg$num_trees, min_node_size = cfg$min_node_size, replace = cfg$replace,
               rsrf_width = cfg$rsrf_width, mtry_mode = "nothingfixed", mtry_rsrf_step_random = NULL,
               mtry_rsrf_step = cfg$mtry, mtry_cart_cart = cfg$mtry, fixed_cart_cart = FALSE,
               rsrf_depth = cfg$rsrf_depth, include_CART_CART = TRUE)
  fit <- NULL
  invisible(capture.output(fit <- do.call(simpleRSRF, args)))
  list(fit = fit, info = list(argumentos = args[setdiff(names(args), c("formula", "data"))],
                              versao = as.character(packageVersion("simpleRSRF"))))
}
# Previsão vetorizada idêntica ao predict() do pacote (verificada com identical() no benchmark e em tests/).
.rsrf_prever_arvore <- function(tr, M) {
  ch <- tr$child_nodeIDs
  nn <- max(length(ch), length(tr$split_values))
  term <- vapply(seq_len(nn), function(i) i > length(ch) || is.null(ch[[i]]), TRUE)
  esq <- dir <- rep(NA_integer_, nn)
  for (i in which(!term)) { esq[i] <- as.integer(ch[[i]][1]); dir[i] <- as.integer(ch[[i]][2]) }
  vv <- tr$split_varIDs; sv <- tr$split_values
  no <- rep(1L, nrow(M))
  repeat {
    a <- which(!term[no]); if (length(a) == 0) break
    na <- no[a]; v <- M[cbind(a, vv[na])]
    no[a] <- ifelse(v <= sv[na], esq[na], dir[na])
  }
  sv[no]
}
prever_rsrf <- function(fit, Xn) {
  f <- fit$fit
  md <- model.frame(f$formula, df_xy(Xn, 0))
  M <- vapply(md, function(col) as.numeric(col), numeric(nrow(md)))
  if (is.null(dim(M))) M <- matrix(M, nrow = 1)
  P <- vapply(f$trees, .rsrf_prever_arvore, numeric(nrow(M)), M = M)
  if (is.null(dim(P))) P <- matrix(P, nrow = nrow(M))
  as.numeric(rowMeans(P))
}
prever_rsrf_pacote <- function(fit, Xn) as.numeric(fit$fit$predict(df_xy(Xn, 0)))

# ---------------- iRF 2.0.0 (Basu et al. 2018), regressão
# Previsão: floresta da iteração k (rf.list[[k]]); k em 1..n_iter é o hiperparâmetro ajustado (um ajuste com
# n.iter = 5 contém as iterações 1..5; sem interactions.return, rf.list[[k]] é idêntico ao de n.iter = k).
# randomForest de regressão com os padrões do pacote: 500 árvores, mtry = floor(p/3), nodesize = 5.
carregar_irf <- function() {
  lib <- Sys.getenv("IRF2_LIB", "$SCRATCH/bench_Rlib_irf2")
  suppressPackageStartupMessages(library(iRF, lib.loc = lib))
  stopifnot(as.character(packageVersion("iRF", lib.loc = lib)) == "2.0.0")
}
ajustar_irf <- function(X, y, cfg, semente) {
  carregar_irf()
  set.seed(semente)
  n_iter <- if (!is.null(cfg$k)) as.integer(cfg$k) else as.integer(cfg$n_iter)
  fit <- NULL
  invisible(capture.output(fit <- suppressWarnings(iRF(x = X, y = y, n.iter = n_iter, ntree = as.integer(cfg$ntree),
                                                       n.core = 1L, verbose = FALSE))))
  list(fit = fit, n_iter = n_iter,
       info = list(n_iter = n_iter, ntree = cfg$ntree, mtry = fit$rf.list[[1]]$mtry, nodesize = 5, versao = "2.0.0"))
}
prever_irf <- function(fit, Xn, k = NULL) {
  if (is.null(k)) k <- fit$n_iter
  as.numeric(predict(fit$fit$rf.list[[k]], Xn))
}

# Extração do iRF por faixa da resposta. Reproduz o passo 2 de iRF() (R/iRF.R, 2.0.0) para a iteração k:
# para b = 1..B, amostra bootstrap das linhas, floresta ponderada pelos pesos da iteração k (importância
# IncNodePurity de rf.list[[k-1]]; uniformes se k = 1), leitura das folhas (readForest) e RIT generalizado.
# Faixas (regra fixa, só com o y do treino):
#   "todas"    : todas as folhas (class.cut = NULL; padrão do pacote para regressão);
#   "superior" : folhas com previsão > tercil superior do y do treino (class.cut nativo);
#   "inferior" : folhas com previsão <= tercil inferior do y do treino (ADAPTAÇÃO: desigualdade invertida).
# As três faixas usam as MESMAS florestas bootstrap (adaptação: evita refazer as florestas e torna as faixas
# comparáveis); o RIT do iRF 2.0.0 não consome o gerador do R, então as amostras bootstrap e as florestas
# são as mesmas de uma chamada nativa iRF(..., interactions.return = k) com a mesma semente.
selecionar_folhas <- function(pred, faixa, limites) {
  switch(faixa, todas = rep(TRUE, length(pred)), superior = pred > limites[["superior"]],
         inferior = pred <= limites[["inferior"]], stop("faixa desconhecida"))
}
entrada_rit <- function(rforest, sel, varnames.grp) {
  rforest <- iRF:::subsetReadForest(rforest, sel)
  nf <- rforest$node.feature
  wt <- rforest$tree.info$size.node
  if (!is.null(varnames.grp)) nf <- iRF:::groupFeature(nf, grp = varnames.grp)
  list(nf = nf, wt = wt)
}
rit_por_faixa <- function(rf.b, xb, yb, rit.param, varnames.grp, faixas, limites) {
  rforest <- iRF::readForest(rf.b, x = xb, y = yb, return.node.feature = TRUE, wt.pred.accuracy = FALSE, n.core = 1)
  out <- list()
  for (fx in faixas) {
    sel <- selecionar_folhas(rforest$tree.info$prediction, fx, limites)
    if (sum(sel) < 2) { out[[fx]] <- character(0); next }
    e <- entrada_rit(rforest, sel, varnames.grp)
    ints <- iRF::RIT(e$nf, weights = e$wt, depth = rit.param$depth, n_trees = rit.param$ntree, branch = rit.param$nchild, n_cores = 1)
    ints$Interaction <- gsub(" ", "_", ints$Interaction)
    attr(ints, "n_folhas") <- sum(sel)
    out[[fx]] <- ints
  }
  out
}
# fit: objeto de ajustar_irf(X, y, cfg com k, semente) chamado IMEDIATAMENTE antes (o estado do gerador do R
# continua do fim de iRF(n.iter = k), como na chamada nativa); se NULL, o ajuste é refeito aqui com a semente.
extrair_irf <- function(X, y, cfg, semente, saida, grupos, fit = NULL) {
  carregar_irf()
  k <- as.integer(cfg$k)
  t0 <- agora()
  if (is.null(fit)) fit <- ajustar_irf(X, y, cfg, semente)
  stopifnot(fit$n_iter == k)
  fit <- fit$fit
  t_floresta <- agora() - t0
  # pesos usados nas florestas da iteração k (como em iRF(): mtry.select.prob atualizado ao fim de cada iteração)
  w <- if (k == 1) rep(1 / ncol(X), ncol(X)) else fit$rf.list[[k - 1]]$importance[, "IncNodePurity"]
  limites <- c(inferior = unname(quantile(y, 1 / 3, type = 7)), superior = unname(quantile(y, 2 / 3, type = 7)))
  faixas <- c("todas", "superior", "inferior")
  rit.param <- list(depth = cfg$rit_depth, ntree = cfg$rit_ntree, nchild = cfg$rit_nchild)
  vgrp <- if (length(unique(grupos)) < length(grupos)) grupos else NULL
  B <- as.integer(cfg$n_bootstrap)
  res <- setNames(vector("list", length(faixas)), faixas); for (fx in faixas) res[[fx]] <- vector("list", B)
  nfolhas <- matrix(NA_real_, B, length(faixas), dimnames = list(NULL, faixas))
  n <- nrow(X)
  for (b in seq_len(B)) {
    sid <- sample(n, n, replace = TRUE)
    rf.b <- iRF::randomForest(X[sid, ], y[sid], ntree = as.integer(cfg$ntree), mtry.select.prob = w, keep.forest = TRUE, track.nodes = TRUE)
    r <- rit_por_faixa(rf.b, X[sid, ], y[sid], rit.param, vgrp, faixas, limites)
    for (fx in faixas) { res[[fx]][[b]] <- r[[fx]]; nfolhas[b, fx] <- if (length(r[[fx]])) attr(r[[fx]], "n_folhas") else 0 }
    rm(rf.b)
  }
  vn <- if (!is.null(vgrp)) unique(vgrp) else colnames(X)
  resumo <- list()
  for (fx in faixas) {
    s <- iRF:::summarizeInteract(res[[fx]], varnames = vn)
    df <- if (length(s$interaction)) data.frame(interacao = names(s$interaction), estabilidade = as.numeric(s$interaction),
                                                 prevalencia = as.numeric(s$prevalence[names(s$interaction)])) else
      data.frame(interacao = character(0), estabilidade = numeric(0), prevalencia = numeric(0))
    df$tamanho <- lengths(strsplit(df$interacao, "_"))
    escrever(df, file.path(saida, sprintf("irf_interacoes_%s.csv", fx)))
    resumo[[fx]] <- list(n_conjuntos = nrow(df), n_pares = sum(df$tamanho == 2), n_ordem_superior = sum(df$tamanho > 2),
                         folhas_por_bootstrap_mediana = median(nfolhas[, fx]))
  }
  imp <- fit$rf.list[[k]]$importance
  escrever(data.frame(coluna = rownames(imp), inc_node_purity = as.numeric(imp[, 1])), file.path(saida, "irf_importancia_iteracao_k.csv"))
  list(status = "ok", k = k, n_bootstrap = B, limites_faixas = as.list(limites), faixas = resumo,
       rit = rit.param, varnames_grp = if (is.null(vgrp)) NULL else vgrp, segundos_florestas_iniciais = t_floresta,
       nota = "RIT do iRF 2.0.0 semeado pelo relógio (RITmain.h): listas não reproduzíveis só pela semente do R")
}

# ---------------- PRF: Random Planted Forest (Hiabu, Mammen & Meyer, arXiv:2012.14563v3), regressão
# randomPlantedForest 0.2.1.9000 (commit 6d6375d, da época do arXiv v3), perda L2 (padrão em regressão),
# sem purificação (não muda a previsão). Ajustados: max_interaction e splits; fixos: ntrees, split_try, t_try.
ajustar_prf <- function(X, y, cfg, semente) {
  suppressPackageStartupMessages(library(randomPlantedForest))
  set.seed(semente)
  fit <- rpf(x = as.data.frame(X), y = y, max_interaction = as.integer(cfg$max_interaction), ntrees = as.integer(cfg$ntrees),
             splits = as.integer(cfg$splits), split_try = as.integer(cfg$split_try), t_try = as.numeric(cfg$t_try),
             purify = FALSE, parallel = FALSE)
  list(fit = fit, info = list(params = fit$params, versao = as.character(packageVersion("randomPlantedForest"))))
}
prever_prf <- function(fit, Xn) as.numeric(predict(fit$fit, new_data = as.data.frame(Xn), type = "numeric")[[1]])
