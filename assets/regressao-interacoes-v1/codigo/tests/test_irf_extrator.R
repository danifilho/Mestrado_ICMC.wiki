# Verificações da implementação do extrator do iRF por faixa (src/metodos.R). Dados sintéticos pequenos;
# NÃO são resultados do estudo. Uso (HPCC): ESTUDO_RAIZ=$PWD Rscript tests/test_irf_extrator.R
raiz <- Sys.getenv("ESTUDO_RAIZ"); source(file.path(raiz, "src", "metodos.R")); carregar_irf()
res <- list(); ok <- function(nome, cond, detalhe = NULL) { res[[nome]] <<- list(ok = isTRUE(cond), detalhe = detalhe); cat(sprintf("[%s] %s\n", if (isTRUE(cond)) "OK" else "FALHOU", nome)); if (!is.null(detalhe)) print(detalhe) }
cfg <- list(k = 2, ntree = 100, n_bootstrap = 4, rit_depth = 5, rit_ntree = 100, rit_nchild = 2)
gerar <- function(n, p, f, s) { set.seed(s); X <- matrix(runif(n * p), n, p, dimnames = list(NULL, sprintf("c%02d", 1:p))); list(X = X, y = f(X) + rnorm(n, 0, 0.25)) }

# 1. Mesmo consumo do gerador do R que a chamada nativa (mesmas amostras bootstrap e florestas)
d <- gerar(300, 5, function(X) 4 * X[, 1] * X[, 2] + X[, 3], 1)
set.seed(11); nat <- suppressWarnings(iRF(x = d$X, y = d$y, n.iter = 2, ntree = 100, n.core = 1, interactions.return = 2, n.bootstrap = 4,
                                        rit.param = list(depth = 5, ntree = 100, nchild = 2, class.id = 1, class.cut = NULL), verbose = FALSE))
s_nat <- .Random.seed
tmp <- tempfile(); dir.create(tmp)
fit <- ajustar_irf(d$X, d$y, cfg, 11)
ok("1a rf.list[[k]] idêntico ao nativo (previsões)", identical(predict(fit$fit$rf.list[[2]], d$X), predict(nat$rf.list[[2]], d$X)))
ex <- extrair_irf(d$X, d$y, cfg, 11, tmp, sprintf("v%d", 1:5), fit = fit)
ok("1b estado final do gerador idêntico ao nativo", identical(.Random.seed, s_nat))

# 2. Entrada do RIT idêntica à do generalizedRIT nativo (faixa 'todas' = class.cut NULL; 'superior' = class.cut)
capt <- new.env(); rit_orig <- get("RIT", envir = asNamespace("iRF"))
espiao <- function(z, ...) { a <- list(...); capt$z <- z; capt$w <- a$weights; rit_orig(z, ...) }
utils::assignInNamespace("RIT", espiao, "iRF")
set.seed(5); rfb <- iRF::randomForest(d$X, d$y, ntree = 50, keep.forest = TRUE, track.nodes = TRUE)
lim <- c(inferior = unname(quantile(d$y, 1/3)), superior = unname(quantile(d$y, 2/3)))
rforest <- iRF::readForest(rfb, x = d$X, y = d$y, return.node.feature = TRUE, wt.pred.accuracy = FALSE, n.core = 1)
for (fx in c("todas", "superior")) {
  cc <- if (fx == "todas") NULL else lim[["superior"]]
  invisible(iRF:::generalizedRIT(rf = rfb, x = d$X, y = d$y, wt.pred.accuracy = FALSE, class.irf = FALSE, varnames.grp = NULL,
                                 cutoff.unimp.feature = 0, rit.param = list(depth = 5, ntree = 100, nchild = 2, class.id = 1, class.cut = cc), n.core = 1))
  e <- entrada_rit(rforest, selecionar_folhas(rforest$tree.info$prediction, fx, lim), NULL)
  ok(sprintf("2 entrada do RIT idêntica ao nativo (%s)", fx), identical(as.matrix(e$nf), as.matrix(capt$z)) && identical(as.numeric(e$wt), as.numeric(capt$w)))
}
# 'inferior' é a desigualdade invertida: complemento exato de 'previsão > Q(1/3)'
sel_inf <- selecionar_folhas(rforest$tree.info$prediction, "inferior", lim)
ok("2c 'inferior' = complemento de class.cut = Q(1/3)", identical(sel_inf, !(rforest$tree.info$prediction > lim[["inferior"]])))
utils::assignInNamespace("RIT", rit_orig, "iRF")

# 3. Sinal conhecido por faixa: região alta definida por (c01, c02); região baixa por (c03, c04)
f3 <- function(X) 3 * (X[, 1] > .5 & X[, 2] > .5) - 3 * (X[, 3] < .5 & X[, 4] < .5)
d3 <- gerar(800, 6, f3, 3)
cfg3 <- modifyList(cfg, list(k = 2, ntree = 200, n_bootstrap = 10))
tmp3 <- tempfile(); dir.create(tmp3)
e3 <- extrair_irf(d3$X, d3$y, cfg3, 3, tmp3, sprintf("v%d", 1:6))
li <- function(fx) read.csv(file.path(tmp3, sprintf("irf_interacoes_%s.csv", fx)))
top <- function(fx, alvo) { l <- li(fx); l <- l[l$tamanho == 2, ]; s <- l$estabilidade[l$interacao == alvo]; if (length(s)) s else 0 }
ok("3a faixa superior: c01_c02 estável (>= 0.8)", top("superior", "c01_c02") >= 0.8, head(li("superior"), 5))
ok("3b faixa inferior: c03_c04 estável (>= 0.8)", top("inferior", "c03_c04") >= 0.8, head(li("inferior"), 5))
ok("3c faixa superior: c03_c04 menos estável que c01_c02", top("superior", "c03_c04") < top("superior", "c01_c02"))

# 4. Grupos de colunas (indicadores do mesmo atributo): rótulos por variável e nenhum par da variável consigo
f4 <- function(X) 4 * X[, 1] * X[, 5] + X[, 2]
d4 <- gerar(500, 6, f4, 4); d4$X[, 5] <- as.numeric(d4$X[, 5] > .6); d4$X[, 6] <- as.numeric(d4$X[, 6] > .5 & d4$X[, 5] == 0)
grp <- c("v1", "v2", "v3", "v4", "v5", "v5")
tmp4 <- tempfile(); dir.create(tmp4)
e4 <- extrair_irf(d4$X, d4$y, modifyList(cfg, list(n_bootstrap = 4)), 4, tmp4, grp)
l4 <- read.csv(file.path(tmp4, "irf_interacoes_todas.csv"))
partes <- strsplit(l4$interacao, "_")
ok("4a rótulos só de variáveis v1..v5", all(unlist(partes) %in% unique(grp)), head(l4))
ok("4b nenhum conjunto repete a mesma variável", all(vapply(partes, function(p) !anyDuplicated(p), TRUE)))

# 5. Não reprodutibilidade do RIT (semente do relógio): duas extrações com a mesma semente e as mesmas florestas
tmp5a <- tempfile(); tmp5b <- tempfile(); dir.create(tmp5a); dir.create(tmp5b)
invisible(extrair_irf(d$X, d$y, cfg, 21, tmp5a, sprintf("v%d", 1:5))); invisible(extrair_irf(d$X, d$y, cfg, 21, tmp5b, sprintf("v%d", 1:5)))
la <- read.csv(file.path(tmp5a, "irf_interacoes_todas.csv")); lb <- read.csv(file.path(tmp5b, "irf_interacoes_todas.csv"))
res[["5 registro: listas idênticas com a mesma semente?"]] <- list(ok = NA, detalhe = identical(la, lb))
cat("5 (registro, não é teste) listas idênticas com a mesma semente:", identical(la, lb), "\n")

# 6. Previsão vetorizada do RSRF idêntica ao predict() do pacote
suppressPackageStartupMessages(library(simpleRSRF))
fr <- ajustar_rsrf(d$X[1:150, ], d$y[1:150], list(num_trees = 3, min_node_size = 5, replace = TRUE, rsrf_width = 5, rsrf_depth = 2, mtry = 2), 7)
ok("6 RSRF: previsão vetorizada identical() ao pacote", identical(prever_rsrf(fr, d$X[151:300, ]), prever_rsrf_pacote(fr, d$X[151:300, ])))

writeLines(toJSON(res, auto_unbox = TRUE, pretty = TRUE, null = "null"), file.path(raiz, "resultados", "testes", "test_irf_extrator.json"))
if (!all(vapply(res, function(r) isTRUE(r$ok) || is.na(r$ok), TRUE))) quit(status = 1)
