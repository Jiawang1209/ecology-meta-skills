#!/usr/bin/env Rscript
# Independent-study continuous-outcome pilot. Data are never interpreted as code.
main <- function() {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) < 2L || any(args %in% c('-h', '--help'))) {
    cat('Usage: Rscript --vanilla analyze.R PREPARED_DIR NEW_OUTPUT_DIR [--library R_LIBRARY] [--python PYTHON]\n')
    return(invisible(NULL))
  }
  prepared <- normalizePath(args[1], mustWork = TRUE)
  output <- path.expand(args[2])
  python <- Sys.getenv('ECOLOGY_META_PYTHON', unset = 'python3')
  if (length(args) > 2L) {
    extra <- args[-c(1, 2)]
    if (length(extra) %% 2L != 0L) stop('Options require values')
    for (i in seq(1L, length(extra), by = 2L)) {
      if (extra[i] == '--library') .libPaths(c(normalizePath(extra[i+1L], mustWork = TRUE), .libPaths()))
      else if (extra[i] == '--python') python <- extra[i+1L]
      else stop('Unknown option: ', extra[i])
    }
  }
  if (file.exists(output) || dir.exists(output)) stop('Output already exists; choose a new version directory')
  if (!requireNamespace('metafor', quietly = TRUE) || !requireNamespace('jsonlite', quietly = TRUE)) {
    stop('Missing metafor/jsonlite. Install into a project library and pass --library; no packages were installed.')
  }
  invocation <- grep('^--file=', commandArgs(FALSE), value = TRUE)
  if (length(invocation) != 1L) stop('Run this file with Rscript, not source()')
  script <- normalizePath(sub('^--file=', '', invocation), mustWork = TRUE)
  prepare_script <- file.path(dirname(script), 'prepare.py')
  Sys.setenv(ECOLOGY_META_RSCRIPT = file.path(R.home('bin'), 'Rscript'))
  check <- suppressWarnings(system2(python, c(shQuote(prepare_script), 'validate', shQuote(prepared)), stdout = TRUE, stderr = TRUE))
  if (!is.null(attr(check, 'status')) && attr(check, 'status') != 0L) {
    stop('Prepared package validation failed: ', paste(check, collapse = '\n'))
  }
  config <- jsonlite::fromJSON(file.path(prepared, 'analysis.json'), simplifyVector = FALSE)
  smd_mode <- identical(config$question$measure, 'SMD')
  effect_axis <- if (smd_mode) "Hedges' g (dimensionless SD units)" else NULL
  original <- jsonlite::fromJSON(file.path(prepared, config$input_file), simplifyVector = FALSE)
  # IDs such as "001" and literal "NA" are data identities, never inferred numbers/missing values.
  effects <- read.csv(file.path(prepared, 'effects.csv'), colClasses = 'character',
                      na.strings = character(), stringsAsFactors = FALSE, check.names = FALSE)
  numeric_columns <- c('treatment_mean', 'control_mean', 'treatment_error', 'control_error',
    'treatment_sd', 'control_sd', 'treatment_n', 'control_n', 'treatment_report_n', 'control_report_n', 'yi', 'vi')
  for (column in numeric_columns) effects[[column]] <- as.numeric(effects[[column]])
  dependent_mode <- identical(config$schema_version, 2L) || identical(config$schema_version, 2)
  covariance <- if (dependent_mode) read.csv(file.path(prepared, config$covariance_file),
    colClasses = 'character', na.strings = character(), check.names = FALSE) else NULL
  scenario_matrix <- function(d, scenario) {
    rows <- covariance[covariance$scenario_id == scenario, , drop = FALSE]
    ids <- d$comparison_id
    rows <- rows[rows$row_id %in% ids & rows$col_id %in% ids, , drop = FALSE]
    if (nrow(rows) != length(ids)^2 || anyDuplicated(paste(rows$row_id, rows$col_id, sep = ':'))) stop('Covariance identities/inventory invalid')
    V <- matrix(NA_real_, length(ids), length(ids), dimnames = list(ids, ids))
    V[cbind(match(rows$row_id, ids), match(rows$col_id, ids))] <- as.numeric(rows$covariance)
    if (any(!is.finite(V)) || !isTRUE(all.equal(V, t(V), tolerance = 1e-12)) ||
        any(abs(diag(V)-d$vi) > 1e-12*pmax(1, abs(d$vi)))) stop('Invalid covariance symmetry/diagonal')
    tryCatch(chol(V), error = function(e) stop('Covariance is not positive definite'))
    V
  }
  design_audit <- if (!is.null(config$design_audit_file))
    jsonlite::fromJSON(file.path(prepared, config$design_audit_file), simplifyVector = FALSE) else NULL
  design_records <- if (is.null(design_audit)) list() else design_audit$records
  design_adjusted <- rep(FALSE, nrow(effects))
  for (record in design_records) design_adjusted <- design_adjusted |
    (effects$scenario_id == record$scenario_id & effects$study_id == record$study_id)
  numbers_match <- function(actual, expected, label, reference_scale = abs(expected)) {
    actual <- as.numeric(actual); expected <- as.numeric(expected); reference_scale <- as.numeric(reference_scale)
    if (length(actual) != length(expected) || length(reference_scale) != length(expected) ||
        any(!is.finite(c(actual, expected, reference_scale))) || any(reference_scale < 0))
      stop('Design audit disagrees with R: ', label)
    positive <- reference_scale > 0
    # Normalize before subtraction, with no floor in the measurement unit.
    # Structural zero scales require equality rather than an arbitrary epsilon.
    difference <- actual[positive]/reference_scale[positive] - expected[positive]/reference_scale[positive]
    if (any(!is.finite(difference)) || any(abs(difference) > 1e-12) ||
        any(actual[!positive] != expected[!positive])) stop('Design audit disagrees with R: ', label)
    invisible(NULL)
  }
  covariance_match <- function(actual, expected, label) {
    if (!identical(dim(actual), dim(expected)) || nrow(expected) != ncol(expected) ||
        any(!is.finite(c(actual, expected))) || any(diag(expected) < 0))
      stop('Design audit disagrees with R: ', label)
    scales <- sqrt(diag(expected)); positive <- scales > 0
    zero_cells <- outer(!positive, rep(TRUE, length(scales))) | outer(rep(TRUE, length(scales)), !positive)
    if (any(actual[zero_cells] != expected[zero_cells])) stop('Design audit disagrees with R: ', label)
    if (any(positive)) {
      # Divide by marginal SDs separately to avoid overflow/underflow in their
      # product. Zero off-diagonal tolerances follow the relevant variance pair.
      a <- sweep(sweep(actual[positive, positive, drop = FALSE], 1, scales[positive], '/'), 2, scales[positive], '/')
      e <- sweep(sweep(expected[positive, positive, drop = FALSE], 1, scales[positive], '/'), 2, scales[positive], '/')
      numbers_match(a, e, label, reference_scale = rep(1, length(e)))
    }
    invisible(NULL)
  }
  audit_matrix <- function(value, nr, nc, label) {
    if (length(value) != nr || any(lengths(value) != nc)) stop('Invalid design matrix dimensions: ', label)
    matrix(as.numeric(unlist(value)), nrow = nr, ncol = nc, byrow = TRUE)
  }
  verify_design_covariance <- function() {
    maximum <- 0
    for (scenario in config$scenarios) {
      d <- effects[effects$scenario_id == scenario$id, , drop = FALSE]
      expected <- matrix(0, nrow(d), nrow(d))
      for (study in unique(d$study_id)) {
        index <- which(d$study_id == study); s <- d[index, , drop = FALSE]
        records <- Filter(function(r) r$scenario_id == scenario$id && r$study_id == study, design_records)
        if (length(records) > 1L) stop('Duplicate design audit study/scenario')
        if (!length(records)) {
          for (i in seq_len(nrow(s))) for (j in seq_len(nrow(s))) {
            expected[index[i], index[j]] <- if (i == j) {
              if (config$question$measure == 'ROM') s$treatment_sd[i]^2/(s$treatment_n[i]*s$treatment_mean[i]^2) +
                s$control_sd[i]^2/(s$control_n[i]*s$control_mean[i]^2)
              else s$treatment_sd[i]^2/s$treatment_n[i] + s$control_sd[i]^2/s$control_n[i]
            } else if (config$question$measure == 'ROM') s$control_sd[i]^2/(s$control_n[i]*s$control_mean[i]^2)
            else s$control_sd[i]^2/s$control_n[i]
          }
          next
        }
        record <- records[[1]]
        ids <- as.character(unlist(record$arm_ids)); comparison_ids <- as.character(unlist(record$comparison_ids))
        if (anyDuplicated(ids) || !identical(comparison_ids, s$comparison_id) ||
            !setequal(ids, c(s$treatment_cohort_id, s$control_cohort_id))) stop('Design audit identities disagree with effects')
        arms <- matrix(NA_real_, length(ids), 3, dimnames = list(ids, c('mean', 'sd', 'n')))
        for (i in seq_len(nrow(s))) for (role in c('treatment', 'control')) {
          id <- s[[paste0(role, '_cohort_id')]][i]
          values <- as.numeric(s[i, paste0(role, c('_mean', '_sd', '_n'))])
          if (all(is.finite(arms[id, ]))) numbers_match(arms[id, ], values, 'reused arm statistics')
          arms[id, ] <- values
        }
        if (!setequal(names(record$arms), ids)) stop('Design audit arm statistics identities differ')
        numbers_match(as.numeric(unlist(record$means)), arms[, 'mean'], 'arm means')
        for (id in ids) numbers_match(as.numeric(unlist(record$arms[[id]][c('mean', 'sd', 'n')])), arms[id, ], 'source arm statistics')
        J <- matrix(0, nrow(s), length(ids))
        for (i in seq_len(nrow(s))) {
          t <- s$treatment_cohort_id[i]; c <- s$control_cohort_id[i]
          J[i, match(t, ids)] <- if (config$question$measure == 'ROM') 1/arms[t, 'mean'] else 1
          J[i, match(c, ids)] <- if (config$question$measure == 'ROM') -1/arms[c, 'mean'] else -1
        }
        J_scales <- matrix(apply(abs(J), 1, max), nrow(J), ncol(J))
        numbers_match(audit_matrix(record$jacobian, nrow(s), length(ids), 'J'), J, 'effect Jacobian', J_scales)
        S <- audit_matrix(record$mean_covariance, length(ids), length(ids), 'S')
        numbers_match(diag(S), arms[, 'sd']^2/arms[, 'n'], 'mean covariance diagonal')
        if (record$method == 'matched_blocks') {
          raw <- do.call(rbind, lapply(record$blocks, function(b) as.numeric(unlist(b$values[ids]))))
          if (nrow(raw) != arms[1, 'n'] || any(arms[, 'n'] != nrow(raw))) stop('Matched block counts disagree')
          numbers_match(colMeans(raw), arms[, 'mean'], 'raw block means',
            ifelse(arms[, 'mean'] == 0, arms[, 'sd'], abs(arms[, 'mean'])))
          numbers_match(apply(raw, 2, stats::sd), arms[, 'sd'], 'raw block SD')
          reference_S <- stats::cov(raw)/nrow(raw)
        } else if (record$method == 'assumed_block_correlation') {
          if (scenario$kind != 'sensitivity') stop('Assumed block correlation cannot enter primary analysis')
          scales <- arms[, 'sd']/sqrt(arms[, 'n'])
          reference_S <- outer(scales, scales)*record$rho
          diag(reference_S) <- scales^2
        } else stop('Unsupported design audit method')
        covariance_match(S, reference_S, 'arm mean covariance')
        block <- J %*% S %*% t(J)
        covariance_match(audit_matrix(record$effect_covariance, nrow(s), nrow(s), 'effect V'), block, "J S J'")
        expected[index, index] <- block
      }
      actual <- scenario_matrix(d, scenario$id)
      covariance_match(actual, expected, 'full sampling covariance V')
      numbers_match(d$vi, diag(expected), 'effect variance diagonal')
      maximum <- max(maximum, abs(actual-expected))
    }
    maximum
  }
  selected <- Filter(function(x) x$id %in% effects$comparison_id, original$comparisons)
  analyst_context <- lapply(selected, function(x) {
    context <- list(comparison_id = x$id,
    assumptions = as.list(x$assumptions), risks = as.list(x$risks), transformations = x$transformations,
    source_class = if (is.null(x$source_class)) 'unspecified' else as.character(x$source_class))
    if (!is.null(x$adoption)) context$adoption <- x$adoption
    context
  })
  synthetic <- length(analyst_context) > 0L && all(vapply(analyst_context, function(x) identical(x$source_class, 'synthetic'), logical(1)))
  warnings <- character()
  add_warning <- function(message) warnings <<- unique(c(warnings, message))
  if (nrow(effects)) {
    # SMD uses exact gamma correction (Hedges g); ROM remains uncorrected.
    library_effects <- metafor::escalc(measure = config$question$measure,
      m1i = effects$treatment_mean, sd1i = effects$treatment_sd, n1i = effects$treatment_n,
      m2i = effects$control_mean, sd2i = effects$control_sd, n2i = effects$control_n,
      vtype = 'LS', correct = smd_mode)
    difference <- max(abs(c(effects$yi - library_effects$yi, effects$vi[!design_adjusted] - library_effects$vi[!design_adjusted])))
    yi_tolerance <- 1e-12*pmax(1, abs(effects$yi))
    vi_tolerance <- 1e-12*pmax(1, abs(effects$vi[!design_adjusted]))
    if (smd_mode) {
      N <- effects$treatment_n + effects$control_n; df <- N-2
      # Cross-library lgamma subtraction can differ by several ulps even at
      # n=2000. This declared precision budget is not a universal libm bound.
      budget <- 8*.Machine$double.eps*(1+abs(lgamma(df/2))+abs(lgamma((df-1)/2))+abs(.5*log(df/2)))
      if (any(!is.finite(budget)) || any(budget > 1e-8)) stop('SMD exact gamma evaluation precision budget exceeds supported limit')
      yi_tolerance <- yi_tolerance + abs(effects$yi)*budget
      vi_tolerance <- vi_tolerance + (effects$yi/sqrt(N))*budget*(effects$yi/sqrt(N))
      effect_check_numerics <- list(method = 'SMD exact log-gamma evaluation with declared cross-library comparison allowance; not a rigorous libm error bound',
        precision_budget_limit = 1e-8, max_precision_budget = max(budget),
        max_yi_tolerance = max(yi_tolerance), max_vi_tolerance = max(vi_tolerance))
    }
    if (!is.finite(difference) || any(!is.finite(c(yi_tolerance, vi_tolerance))) ||
        any(abs(effects$yi-library_effects$yi) > yi_tolerance) ||
        any(abs(effects$vi[!design_adjusted]-library_effects$vi[!design_adjusted]) > vi_tolerance)) stop('Effect sizes disagree with metafor')
    if (config$question$measure == 'ROM' && any(effects$treatment_sd/effects$treatment_mean > 1 | effects$control_sd/effects$control_mean > 1))
      add_warning('Some coefficients of variation exceed one: the uncorrected ROM/LS approximation needs particular caution.')
  } else difference <- 0
  if (!is.null(design_audit)) design_difference <- verify_design_covariance()
  dir.create(dirname(output), recursive = TRUE, showWarnings = FALSE)
  stage <- tempfile(pattern = '.meta-model-', tmpdir = dirname(output))
  dir.create(stage)
  published <- FALSE
  owned_output <- FALSE
  marker <- file.path(output, paste0('.owner-', basename(stage)))
  marker_token <- basename(stage)
  owns_output <- function() isTRUE(owned_output) && file.exists(marker) &&
    identical(tryCatch(readLines(marker, warn = FALSE), error = function(e) character()), marker_token)
  on.exit({
    if (!published) {
      unlink(stage, recursive = TRUE)
      if (owns_output()) unlink(output, recursive = TRUE)
    }
  }, add = TRUE)
  fits <- list()
  fit_dependent <- function(d, scenario, method) {
    k <- length(unique(d$study_id)); m <- nrow(d)
    row <- list(scenario_id = scenario, method = if (k < 2L) 'none' else method,
      test = if (method == 'FE') 'z' else 't_study_df', status = 'not_estimable', k = k, n_effects = m,
      comparison_ids = as.list(d$comparison_id), study_ids = as.list(unique(d$study_id)),
      estimate = NA_real_, se = NA_real_, ci_lower = NA_real_, ci_upper = NA_real_, p_value = NA_real_,
      tau2 = NA_real_, Q = NA_real_, I2 = NA_real_, df = if (k > 1L && method != 'FE') k-1 else NA_real_,
      engine = 'rma.mv', reason = '')
    if (k < 2L) {
      row$status <- 'single_study_correlated_effects'
      row$test <- 'none'
      row$reason <- 'Only one independent study with multiple correlated effects: show effects individually; no cross-study pooled estimate'
      return(row)
    }
    V <- scenario_matrix(d, scenario)
    if (k == 2L) add_warning('Only two independent studies in a covariance-aware scenario; very limited inference.')
    model <- tryCatch(withCallingHandlers({
      if (method == 'FE') metafor::rma.mv(yi = d$yi, V = V, data = d, method = 'FE', test = 'z')
      else metafor::rma.mv(yi = yi, V = V, random = ~1 | study_id/comparison_id, data = d,
                          method = 'REML', test = 't', dfs = k-1)
    }, warning = function(w) { add_warning(paste(scenario, method, conditionMessage(w))); invokeRestart('muffleWarning') }), error = function(e) e)
    if (inherits(model, 'error')) {
      row$status <- 'fit_failed'; row$reason <- conditionMessage(model)
      add_warning(paste(scenario, method, 'fit failed:', row$reason)); return(row)
    }
    row$status <- 'pooled'; row$estimate <- as.numeric(model$b); row$se <- as.numeric(model$se)
    row$ci_lower <- as.numeric(model$ci.lb); row$ci_upper <- as.numeric(model$ci.ub); row$p_value <- as.numeric(model$pval)
    row$Q <- as.numeric(model$QE); row$variance_components <- as.list(model$sigma2)
    row$reason <- if (method == 'FE') 'Generalized least squares using the full sampling covariance V' else
      'Study/effect random intercepts and full sampling V; t inference uses declared independent-study count minus one df; not Knapp-Hartung or CR2'
    row
  }
  fit <- function(d, scenario, method) {
    if (dependent_mode && anyDuplicated(d$study_id)) return(fit_dependent(d, scenario, method))
    k <- nrow(d)
    row <- list(scenario_id = scenario, method = if (k < 2L) 'none' else method, test = if (method == 'FE') 'z' else 'knha',
                status = 'not_estimable', k = k, comparison_ids = as.list(d$comparison_id),
                study_ids = as.list(d$study_id), estimate = NA_real_, se = NA_real_, ci_lower = NA_real_,
                ci_upper = NA_real_, p_value = NA_real_, tau2 = NA_real_, Q = NA_real_, I2 = NA_real_, df = NA_real_, reason = '')
    if (smd_mode) {
      row$effect_measure <- "Hedges' g"
      row$effect_unit <- config$effect_method$effect_unit
      row$native_unit <- config$question$unit
      row$bias_correction <- 'exact_gamma'
      row$variance_method <- 'LS'
    }
    if (dependent_mode) { row$n_effects <- nrow(d); row$engine <- 'rma.uni'; if (nrow(d)) scenario_matrix(d, scenario) }
    if (!k) { row$test <- 'none'; row$reason <- 'No studies remain after the declared selection or whole-study omission'; return(row) }
    if (anyDuplicated(d$study_id)) stop('A scenario contains repeated studies; covariance is not implemented')
    if (k == 1L) {
      row$status <- 'single_study_descriptive'
      row$reason <- 'One study: individual effect and pointwise approximate interval only; no pooled model fitted'
      row$test <- 'pointwise_normal_approximation_not_pooled'
      row$estimate <- d$yi[1]; row$se <- sqrt(d$vi[1])
      row$ci_lower <- row$estimate - qnorm(.975)*row$se
      row$ci_upper <- row$estimate + qnorm(.975)*row$se
      return(row)
    }
    if (k == 2L) add_warning('Only two independent studies in at least one scenario: very limited heterogeneity and pooled inference.')
    model <- tryCatch(withCallingHandlers(
      metafor::rma.uni(yi = d$yi, vi = d$vi, method = method, test = row$test),
      warning = function(w) { add_warning(paste(scenario, method, conditionMessage(w))); invokeRestart('muffleWarning') }),
      error = function(e) e)
    if (inherits(model, 'error')) {
      row$status <- 'fit_failed'; row$reason <- conditionMessage(model)
      add_warning(paste(scenario, method, 'fit failed:', row$reason)); return(row)
    }
    row$status <- 'pooled'
    row$estimate <- as.numeric(model$b); row$se <- as.numeric(model$se)
    row$ci_lower <- as.numeric(model$ci.lb); row$ci_upper <- as.numeric(model$ci.ub)
    row$p_value <- as.numeric(model$pval); row$tau2 <- as.numeric(model$tau2)
    row$df <- if (method == 'FE') NA_real_ else as.numeric(model$k - model$p)
    row$Q <- as.numeric(model$QE); row$I2 <- as.numeric(model$I2)
    fits[[paste(scenario, method, sep = ':')]] <<- model
    row
  }
  models <- list()
  for (scenario in config$scenarios) {
    d <- effects[effects$scenario_id == scenario$id, , drop = FALSE]
    independent_count <- if (dependent_mode) length(unique(d$study_id)) else nrow(d)
    for (method in if (independent_count < 2L) 'none' else c('REML', 'FE')) models[[length(models)+1L]] <- fit(d, scenario$id, method)
  }
  primary_scenarios <- Filter(function(s) s$kind == 'primary', config$scenarios)
  leave_out <- list()
  for (scenario in primary_scenarios) {
    d <- effects[effects$scenario_id == scenario$id, , drop = FALSE]
    for (study in unique(d$study_id)) {
      result <- fit(d[d$study_id != study, , drop = FALSE], scenario$id, 'REML')
      result$omitted_study <- study
      leave_out[[length(leave_out)+1L]] <- result
    }
  }
  if (!length(primary_scenarios)) add_warning('No primary scenario supplied; all outputs are sensitivity/descriptive only.')
  result <- list(schema_version = 1, question = config$question,
    effect_definition = if (smd_mode) "Hedges' g: treatment minus control divided by pooled SD, exact gamma bias correction; LS independent-group sampling variance; dimensionless SD units" else if (config$question$measure == 'ROM') 'Uncorrected ln(treatment/control); LS independent-group sampling variance' else 'Treatment minus control; LS independent-group sampling variance',
    effect_check_max_abs_difference = difference, models = models, leave_one_study = leave_out,
    analyst_context = analyst_context, synthetic_demonstration = synthetic,
    warnings = as.list(warnings), limitations = c('One independent comparison per study per scenario; study identity and eligibility are analyst declarations.',
      'Source pins and arithmetic validation do not certify experimental independence, missingness or unit comparability.',
      'No paired/clustered/shared-control joint model, publication-bias test, moderator analysis or automatic scientific approval.'),
    versions = list(R = R.version.string, metafor = as.character(utils::packageVersion('metafor')), jsonlite = as.character(utils::packageVersion('jsonlite'))))
  if (smd_mode) {
    result$effect_method <- config$effect_method
    result$effect_check_numerics <- effect_check_numerics
    result$limitations <- c(result$limitations,
      'Hedges g uses independent normal groups and homoscedastic population variances; computable unequal or zero arm SD does not establish homoscedasticity.',
      'One source-defined outcome and native unit per input; dimensionless effects do not establish construct equivalence across scales or outcomes.')
  }
  if (dependent_mode) result$limitations <- c(
    'Only evidenced independent treatment arms and same-time identical shared controls are supported; V is indexed by effect identity.',
    'Independent study count is declared and source-checked, not inferred from DOI or effect rows.',
    'Multilevel t df uses independent studies minus one; it is not a general small-sample guarantee, KH adjustment or cluster-robust inference.',
    'Paired/blocked within-contrast and repeated-time covariance, moderator/bias analysis and automatic scientific approval remain unsupported.')
  if (!is.null(design_audit)) {
    result$sampling_design_audit <- design_audit
    result$variance_check_max_abs_difference <- design_difference
    result$effect_definition <- if (config$question$measure == 'ROM')
      "Uncorrected ln(treatment/control); design-adjusted delta sampling covariance V = J S J' where declared; otherwise independent-arm LS covariance" else
      "Treatment minus control; design-adjusted sampling covariance V = J S J' where declared; otherwise independent-arm LS covariance"
    result$limitations <- c(
      'Only declared complete matched biological blocks or explicit assumed block correlations are supported, with one common control at one time/depth.',
      'Matched-block identities require source evidence; assumed rho is a sensitivity assumption, not source-estimated or evidence of real pairing.',
      'Source marginal SD/n remain unchanged; design-adjusted effect variances are not author-reported arm SD.',
      'Independent study count is declared and source-checked; multilevel t df is studies minus one, not KH, CR2 or a small-sample guarantee.',
      'Incomplete blocks, repeated-time covariance, arbitrary sampling matrices, moderator/bias analysis and automatic scientific approval remain unsupported.')
  }
  to_table <- function(rows) {
    if (!length(rows)) return(data.frame(status = character()))
    keys <- unique(unlist(lapply(rows, names)))
    do.call(rbind, lapply(rows, function(row) {
      as.data.frame(lapply(setNames(keys, keys), function(key) {
        value <- row[[key]]
        if (is.null(value)) return(NA_character_)
        if (is.list(value)) return(paste(unlist(value), collapse = '; '))
        value
      }), stringsAsFactors = FALSE)
    }))
  }
  jsonlite::write_json(result, file.path(stage, 'results.json'), pretty = TRUE, auto_unbox = TRUE, na = 'null', digits = NA)
  write.csv(to_table(models), file.path(stage, 'models.csv'), row.names = FALSE, na = '')
  write.csv(to_table(leave_out), file.path(stage, 'leave-one-study.csv'), row.names = FALSE, na = '')
  writeLines(capture.output(sessionInfo()), file.path(stage, 'sessionInfo.txt'))
  file.copy(script, file.path(stage, 'analysis-executed.R'))
  plot_devices <- function(name, draw, height = 6) {
    grDevices::pdf(file.path(stage, paste0(name, '.pdf')), width = 10, height = height, family = 'Helvetica', useDingbats = FALSE)
    tryCatch(draw(), finally = grDevices::dev.off())
    grDevices::png(file.path(stage, paste0(name, '.png')), width = 1800, height = round(height*180), res = 180, type = 'cairo')
    tryCatch(draw(), finally = grDevices::dev.off())
  }
  first <- if (length(primary_scenarios)) primary_scenarios[[1]] else config$scenarios[[1]]
  main_data <- effects[effects$scenario_id == first$id, , drop = FALSE]
  main_model <- Filter(function(x) x$scenario_id == first$id, models)[[1]]
  # Pagination is presentation-only: every page uses the full selection's axis
  # and the one already-fitted global model, never a page-subset model.
  forest_page_limit <- 40L
  forest_rows <- if (nrow(main_data)) split(seq_len(nrow(main_data)),
    ceiling(seq_len(nrow(main_data))/forest_page_limit)) else list(integer())
  forest_height <- max(6, 2.5 + max(lengths(forest_rows))*.23)
  forest_pooled <- nrow(main_data) > 0L && main_model$status == 'pooled'
  forest_alim <- forest_xlim <- NULL
  if (nrow(main_data)) {
    intervals <- c(main_data$yi-qnorm(.975)*sqrt(main_data$vi), main_data$yi+qnorm(.975)*sqrt(main_data$vi))
    if (forest_pooled) intervals <- c(intervals, main_model$ci_lower, main_model$ci_upper)
    bounds <- range(c(0, intervals)); span <- max(diff(bounds), .05)
    forest_alim <- bounds + c(-.05, .05)*span
    forest_xlim <- bounds + c(-.8, .7)*span
  }
  forest_png <- function(page) if (page == 1L) 'forest.png' else sprintf('forest-%03d.png', page)
  draw_forest_page <- function(page) {
    d <- main_data[forest_rows[[page]], , drop = FALSE]
    if (!nrow(d)) { plot.new(); text(.5, .5, 'No eligible effects'); return(invisible(NULL)) }
    metafor::forest(d$yi, vi = d$vi,
      slab = if (dependent_mode) paste(d$study_id, d$comparison_id, sep = ' / ') else d$study_id,
      xlab = if (smd_mode) effect_axis else if (config$question$measure == 'ROM') 'Log response ratio (treatment / control)' else paste('Mean difference (', config$question$unit, ')'),
      alim = forest_alim, xlim = forest_xlim,
      ylim = c(-3, nrow(d)+3), header = c(if (dependent_mode) 'Study / contrast: pointwise 95% CI' else 'Study: pointwise 95% CI', 'Effect [95% CI]'),
      refline = 0, cex = .85)
    if (forest_pooled && page == length(forest_rows)) {
      method_label <- if (main_model$test == 'knha') 'REML pooled: Knapp-Hartung 95% CI' else 'REML multilevel: t CI with independent-study df'
      pooled_label <- if (length(forest_rows) > 1L) paste0('ALL ', nrow(main_data), ' effects (',
        main_model$k, ' studies)') else method_label
      metafor::addpoly(x = main_model$estimate, ci.lb = main_model$ci_lower, ci.ub = main_model$ci_upper,
                      row = -1, mlab = pooled_label, cex = .8)
      if (length(forest_rows) > 1L) text(forest_xlim[1], -2, method_label, adj = c(0, .5), cex = .7)
    }
    heading <- paste(config$question$outcome, '-', first$id)
    if (length(forest_rows) > 1L) heading <- paste0(heading, ' [page ', page, '/', length(forest_rows), ']')
    title(main = heading, sub = if (synthetic) 'SYNTHETIC DEMONSTRATION - not empirical evidence' else 'Selected contrasts; original values and assumptions retained in the input data')
  }
  if (length(forest_rows) == 1L) {
    plot_devices('forest', function() draw_forest_page(1L), height = forest_height)
  } else {
    grDevices::pdf(file.path(stage, 'forest.pdf'), width = 10, height = forest_height,
                  family = 'Helvetica', useDingbats = FALSE, onefile = TRUE)
    tryCatch(for (page in seq_along(forest_rows)) draw_forest_page(page), finally = grDevices::dev.off())
    for (page in seq_along(forest_rows)) {
      grDevices::png(file.path(stage, forest_png(page)), width = 1800, height = round(forest_height*180), res = 180, type = 'cairo')
      tryCatch(draw_forest_page(page), finally = grDevices::dev.off())
    }
  }
  forest_index <- list(schema_version = 1, scenario_id = first$id, scenario_kind = first$kind,
    n_effects = nrow(main_data), independent_study_count = length(unique(main_data$study_id)),
    comparison_ids = as.list(main_data$comparison_id), pointwise_interval = '95% normal approximation',
    pooled_scope = if (forest_pooled) 'all_selected_effects' else 'none', pooled_status = main_model$status,
    pooled_comparison_ids = if (forest_pooled) as.list(main_data$comparison_id) else list(),
    pooled_study_count = if (forest_pooled) main_model$k else 0L,
    pooled_interval = if (forest_pooled) main_model$test else 'none',
    max_effects_per_page = forest_page_limit, height_inches = forest_height,
    axis_limits = as.list(forest_alim), plot_limits = as.list(forest_xlim),
    pages = lapply(seq_along(forest_rows), function(page) list(page = page, png = forest_png(page),
      n_effects = length(forest_rows[[page]]), comparison_ids = as.list(main_data$comparison_id[forest_rows[[page]]]),
      shows_global_pooled = forest_pooled && page == length(forest_rows))))
  jsonlite::write_json(forest_index, file.path(stage, 'forest-pages.json'), pretty = TRUE, auto_unbox = TRUE, digits = NA)
  plot_devices('sensitivity', function() {
    rows <- Filter(function(x) is.finite(x$estimate) && is.finite(x$ci_lower) && is.finite(x$ci_upper), models)
    if (!length(rows)) { plot.new(); text(.5, .5, 'No estimable scenarios'); return(invisible(NULL)) }
    low <- vapply(rows, function(x) x$ci_lower, numeric(1)); high <- vapply(rows, function(x) x$ci_upper, numeric(1))
    y <- rev(seq_along(rows))
    # Hedges g's explicit unit label needs space above the method footer.
    par(mar = c(if (smd_mode) 6 else 5, 12, 4, 2))
    plot(vapply(rows, function(x) x$estimate, numeric(1)), y, xlim = range(c(0, low, high)),
         ylim = c(.5, length(rows)+.5), yaxt = 'n', ylab = '', xlab = if (smd_mode) paste(effect_axis, 'with 95% CI') else if (config$question$measure == 'ROM') 'Log response ratio with 95% CI' else paste('Mean difference with 95% CI (', config$question$unit, ')'),
         pch = 19, main = paste(if (synthetic) 'SYNTHETIC:' else '', config$question$outcome, '- declared sensitivity scenarios'))
    segments(low, y, high, y)
    axis(2, at = y, labels = vapply(rows, function(x) paste0(gsub('_', ' ', x$scenario_id), '\n', if (x$status == 'pooled') x$method else 'Individual', ' (k=', x$k, ')'), character(1)), las = 1, cex.axis = .75)
    abline(v = 0, lty = 2, col = '#64748b')
    pooled <- Filter(function(x) x$status == 'pooled', rows)
    labels <- character()
    if (any(vapply(pooled, function(x) identical(x$test, 'knha'), logical(1))))
      labels <- c(labels, 'Pooled REML: Knapp-Hartung')
    if (any(vapply(pooled, function(x) identical(x$test, 't_study_df'), logical(1))))
      labels <- c(labels, 'Covariance-aware GLS/multilevel models: study-df t')
    for (row in Filter(function(x) x$method == 'FE', pooled)) labels <- unique(c(labels,
      if (identical(row$engine, 'rma.mv')) 'FE: GLS' else 'FE: common-effect'))
    footer <- if (!length(pooled)) 'Individual: pointwise normal approximation; no pooled model fitted.' else paste(labels, collapse = '; ')
    mtext(footer, side = 1, line = if (smd_mode) 4.5 else 3.5, cex = .7)
  }, height = max(5, length(models)*.35+2))
  report <- c('# Executed ecological meta-analysis', '', config$question$text, '',
    if (smd_mode) paste('Outcome:', config$question$outcome, '; native unit:', config$question$unit,
      "; measure: Hedges' g (SMD); effect unit: dimensionless SD units") else
      paste('Outcome:', config$question$outcome, '; unit:', config$question$unit, '; measure:', config$question$measure),
    result$effect_definition, '', '## Model results', '')
  if (smd_mode) report <- c(report,
    paste('Numerical check:', effect_check_numerics$method),
    sprintf('Maximum absolute discrepancy: %.6g; maximum allowed yi/vi discrepancies: %.6g / %.6g; maximum gamma comparison precision budget: %.6g (limit 1e-8). These are arithmetic comparison allowances, not statistical uncertainty.',
      difference, effect_check_numerics$max_yi_tolerance, effect_check_numerics$max_vi_tolerance, effect_check_numerics$max_precision_budget), '')
  for (row in models) report <- c(report, sprintf('- %s / %s: %s; k=%d; test=%s; df=%s; estimate=%s; 95%% CI=[%s, %s]. %s', row$scenario_id, row$method, row$status, row$k,
    row$test, format(row$df), format(row$estimate, digits = 6), format(row$ci_lower, digits = 6), format(row$ci_upper, digits = 6), row$reason))
  report_limitations <- result$limitations
  if (dependent_mode) report_limitations[grepl('multilevel t df', report_limitations, ignore.case = TRUE)] <-
    'Inference is conditional: one contrast per independent study uses REML with Knapp-Hartung; repeated-study contrasts use multilevel t with independent studies minus one df, not KH, CR2 or a small-sample guarantee. Single-study scenarios have no cross-study pooled fit.'
  report <- c(report, '', '## Warnings and interpretation', '', paste('-', c(warnings, report_limitations)), '',
    'Study/alternative selections, source interpretation, risk of bias and eligibility must be read alongside the research workbook. No automatic human approval is implied.')
  report <- c(report, '', '## Declared analyst assumptions and risks (not author-reported facts)', '')
  for (context in analyst_context) {
    report <- c(report, paste('###', context$comparison_id),
      paste('- Assumption:', unlist(context$assumptions)), paste('- Risk:', unlist(context$risks)), '')
    if (!is.null(context$adoption)) {
      a <- context$adoption
      report <- c(report, paste('- Adoption role:', a$role), paste('- Adoption basis:', a$basis),
        paste('- Source design:', a$source_design), paste('- Analysis interpretation:', a$interpretation),
        paste('- Adoption evidence:', a$evidence$source_id, a$evidence$locator, a$evidence$quote),
        paste('- Adoption assumption:', unlist(a$assumptions)), paste('- Adoption risk:', unlist(a$risks)),
        paste('- Known invalid replication:', a$known_invalid_replication), '')
    }
  }
  if (!is.null(design_audit)) {
    report <- c(report, '', "## Sampling design: independent R check of V = J S J'", '')
    for (record in design_records) report <- c(report,
      paste('-', record$scenario_id, '/', record$study_id, ':', record$method,
        if (!is.null(record$rho)) paste0('; rho=', record$rho, ' (assumed, not source-estimated)') else '; matched biological blocks'),
      paste('  Basis:', record$rationale), paste('  Evidence:', record$evidence$source_id, record$evidence$locator, record$evidence$quote))
  }
  if (length(forest_rows) > 1L) report <- c(report, '', '## Forest pages', '',
    paste0('[Complete forest (', length(forest_rows), ' pages)](forest.pdf)'), '',
    vapply(seq_along(forest_rows), function(page) paste0('- [Page ', page, '](', forest_png(page), ')'), character(1)))
  writeLines(report, file.path(stage, 'report.md'))
  if (file.exists(output) || dir.exists(output)) stop('Output appeared during execution; refusing replacement')
  # An exclusive creation cannot replace another process's empty directory.
  if (!dir.create(output, showWarnings = FALSE)) stop('Output appeared during publication; refusing replacement')
  owned_output <- TRUE
  writeLines(marker_token, marker)
  for (file in list.files(stage, full.names = TRUE, all.files = TRUE, no.. = TRUE)) {
    if (!owns_output()) stop('Output ownership changed during publication')
    if (!file.rename(file, file.path(output, basename(file)))) stop('Could not publish output file')
  }
  unlink(marker)
  unlink(stage, recursive = TRUE)
  published <- TRUE
  cat('Model/plot output:', normalizePath(output), '\n')
}

tryCatch(main(), error = function(e) { message('Analysis failed: ', conditionMessage(e)); quit(status = 1L) })
