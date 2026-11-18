# Executa UMA tarefa. Uso: Rscript src/executar_tarefa.R tarefa.json   (ESTUDO_RAIZ = raiz do estudo)
# Campos: id, conjunto, metodo (media | rf | if | rsrf | irf | prf), etapa (interno | externo | estabilidade | piloto),
# repeticao, fold, fold_interno, variante (principal | semente | subamostra), indice_subamostra, semente,
# configs (lista; etapa interno) ou cfg (demais), extrair (lógico), saida.
# - interno: treino = treino externo sem o fold interno; prevê o fold interno para cada configuração.
# - externo: treino = treino externo; prevê o teste externo; extrai (IF: EIM; iRF: interações por faixa;
#   RF: importância por permutação nos 3 folds internos).
# - estabilidade: treino externo designado (variante semente) ou subamostra de 80 % dos grupos (variante
#   subamostra; o RF valida nos 20 % restantes do mesmo treino). Só extração.
# Nunca usa o teste externo para escolher nada.
a <- commandArgs(TRUE)
T <- jsonlite::fromJSON(a[1], simplifyVector = TRUE, simplifyDataFrame = FALSE)
raiz <- Sys.getenv("ESTUDO_RAIZ")
source(file.path(raiz, "src", "metodos.R"))
setDTthreads(1)
dir.create(T$saida, recursive = TRUE, showWarnings = FALSE)
D <- fread(file.path(raiz, "data", "processed", paste0(T$conjunto, ".csv")))
mapa <- fromJSON(file.path(raiz, "configs", "mapa_variaveis.json"))[[T$conjunto]]
colsX <- mapa$colunas
X <- as.matrix(D[, ..colsX]); storage.mode(X) <- "double"
colnames(X) <- sprintf("c%02d", seq_along(colsX))
y <- as.numeric(D$y)   # inteiro no Abalone (anéis); o simpleRSRF exige double; valores inalterados
vars <- unlist(mapa$variavel_original[colsX])
grupos_var <- sprintf("v%d", match(vars, unique(vars)))   # variável original de cada coluna
P <- fromJSON(file.path(raiz, "data", "processed", "particoes", paste0(T$conjunto, ".json")), simplifyVector = FALSE)
ext <- Filter(function(e) e$repeticao == T$repeticao && e$fold == T$fold, P$externas)[[1]]
teste <- unlist(ext$teste); treino <- setdiff(seq_len(nrow(X)), teste)
internos <- lapply(ext$internos_validacao, unlist)

info <- list(id = T$id, conjunto = T$conjunto, metodo = T$metodo, etapa = T$etapa, repeticao = T$repeticao, fold = T$fold,
             variante = T$variante, semente = T$semente, inicio = format(Sys.time(), "%Y-%m-%dT%H:%M:%S%z"),
             no = Sys.info()[["nodename"]], versao_R = R.version.string)
m <- T$metodo
salvar_pred <- function(linhas, p, arq) fwrite(data.table(linha = linhas, y = y[linhas], previsao = p), file.path(T$saida, arq))

if (T$etapa %in% c("interno", "piloto_interno")) {
  j <- as.integer(T$fold_interno)
  val <- internos[[j]]; tr <- setdiff(treino, val)
  info$n_treino <- length(tr); info$n_validacao <- length(val)
  tempos <- list()
  cfgs <- T$configs
  if (m == "irf") {
    feitos <- vapply(cfgs, function(c) file.exists(file.path(T$saida, paste0("pred_", c$cfg_id, ".csv"))), TRUE)
    if (!all(feitos)) {
      # n.iter = 5: um ajuste dá todas as iterações
      t0 <- agora(); fit <- ajustar_irf(X[tr, ], y[tr], modifyList(cfgs[[1]], list(k = NULL)), T$semente); t_aj <- agora() - t0
      for (c in cfgs) {
        t1 <- agora(); p <- prever_irf(fit, X[val, , drop = FALSE], k = as.integer(c$k))
        stopifnot(length(p) == length(val), all(is.finite(p)))
        salvar_pred(val, p, paste0("pred_", c$cfg_id, ".csv"))
        tempos[[c$cfg_id]] <- list(segundos_ajuste_compartilhado = t_aj, segundos_previsao = agora() - t1)
      }
    }
  } else {
    for (c in cfgs) {
      arq <- paste0("pred_", c$cfg_id, ".csv")
      if (file.exists(arq <- file.path(T$saida, arq))) next
      t0 <- agora(); fit <- get(paste0("ajustar_", m))(X[tr, , drop = FALSE], y[tr], c, T$semente); t_aj <- agora() - t0
      t1 <- agora(); p <- get(paste0("prever_", m))(fit, X[val, , drop = FALSE])
      stopifnot(length(p) == length(val), all(is.finite(p)))
      salvar_pred(val, p, basename(arq))
      tempos[[c$cfg_id]] <- list(segundos_ajuste = t_aj, segundos_previsao = agora() - t1)
      rm(fit); invisible(gc())
    }
  }
  info$tempos <- tempos
} else {
  cfg <- T$cfg
  info$cfg <- cfg
  dn <- file.path(T$saida, "nativo"); dir.create(dn, showWarnings = FALSE)
  if (T$variante == "subamostra") {
    tr <- unlist(P$estabilidade$subamostras[[as.integer(T$indice_subamostra)]])
    comp <- setdiff(treino, tr)   # 20 % dos grupos do treino designado (validação do controle de importância)
  } else { tr <- treino; comp <- NULL }
  info$n_treino <- length(tr)
  fit <- NULL
  prever_teste <- T$etapa %in% c("externo", "piloto")
  # ajuste de previsão: sempre no externo; na estabilidade só o iRF (a extração parte da floresta da iteração k)
  # e o RF da subamostra (validado nos 20 % restantes)
  if (prever_teste || m == "irf" || (m == "rf" && !is.null(comp))) {
    t0 <- agora(); fit <- get(paste0("ajustar_", m))(X[tr, , drop = FALSE], y[tr], cfg, T$semente); info$segundos_ajuste <- agora() - t0
    info$ajuste <- fit$info
    if (prever_teste) {
      t1 <- agora(); p <- get(paste0("prever_", m))(fit, X[teste, , drop = FALSE]); info$segundos_previsao <- agora() - t1
      stopifnot(length(p) == length(teste), all(is.finite(p)))
      salvar_pred(teste, p, "pred_teste.csv")
    }
    if (m == "if") { fit <- NULL; invisible(gc()) }   # a EIM vem de outra chamada (extrair_if)
  }
  if (isTRUE(T$extrair)) {
    t2 <- agora()
    if (m == "if") info$extracao <- extrair_if(X[tr, , drop = FALSE], y[tr], cfg, T$semente, dn)
    if (m == "irf") info$extracao <- extrair_irf(X[tr, , drop = FALSE], y[tr], cfg, T$semente, dn, grupos_var, fit = fit)
    if (m == "rf") {
      R <- as.integer(cfg$repeticoes_permutacao)
      if (is.null(comp)) {   # 3 folds internos do treino (principal e sementes)
        imps <- lapply(seq_along(internos), function(j) {
          val <- internos[[j]]; trj <- setdiff(treino, val)
          fj <- ajustar_rf(X[trj, ], y[trj], cfg, T$semente + j)
          cbind(fold_interno = j, importancia_permutacao(fj, X[val, ], y[val], grupos_var, R, T$semente + 100 + j))
        })
        imp <- do.call(rbind, imps)
      } else {
        fj <- fit
        imp <- cbind(fold_interno = 0, importancia_permutacao(fj, X[comp, ], y[comp], grupos_var, R, T$semente + 100))
      }
      escrever(imp, file.path(dn, "rf_importancia_permutacao.csv"))
      info$extracao <- list(status = "ok", validacao = if (is.null(comp)) "3 folds internos" else "20 % dos grupos fora da subamostra", repeticoes = R)
    }
    info$segundos_extracao <- agora() - t2
  }
}
info$memoria_R_mb <- sum(gc()[, 6])
info$status <- "ok"
info$fim <- format(Sys.time(), "%Y-%m-%dT%H:%M:%S%z")
writeLines(toJSON(info, auto_unbox = TRUE, null = "null", digits = NA, pretty = TRUE), file.path(T$saida, "info.json"))
