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
  selected <- Filter(function(x) x$id %in% effects$comparison_id, original$comparisons)
  analyst_context <- lapply(selected, function(x) list(comparison_id = x$id,
    assumptions = as.list(x$assumptions), risks = as.list(x$risks), transformations = x$transformations,
    source_class = if (is.null(x$source_class)) 'unspecified' else as.character(x$source_class)))
  synthetic <- length(analyst_context) > 0L && all(vapply(analyst_context, function(x) identical(x$source_class, 'synthetic'), logical(1)))
  warnings <- character()
  add_warning <- function(message) warnings <<- unique(c(warnings, message))
  if (nrow(effects)) {
    # correct=FALSE explicitly fixes the estimand as uncorrected log(mean_t/mean_c).
    library_effects <- metafor::escalc(measure = config$question$measure,
      m1i = effects$treatment_mean, sd1i = effects$treatment_sd, n1i = effects$treatment_n,
      m2i = effects$control_mean, sd2i = effects$control_sd, n2i = effects$control_n,
      vtype = 'LS', correct = FALSE)
    difference <- max(abs(c(effects$yi - library_effects$yi, effects$vi - library_effects$vi)))
    if (!is.finite(difference) || any(abs(effects$yi-library_effects$yi) > 1e-12*pmax(1, abs(effects$yi))) ||
        any(abs(effects$vi-library_effects$vi) > 1e-12*pmax(1, abs(effects$vi)))) stop('Effect sizes disagree with metafor')
    if (config$question$measure == 'ROM' && any(effects$treatment_sd/effects$treatment_mean > 1 | effects$control_sd/effects$control_mean > 1))
      add_warning('Some coefficients of variation exceed one: the uncorrected ROM/LS approximation needs particular caution.')
  } else difference <- 0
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
    effect_definition = if (config$question$measure == 'ROM') 'Uncorrected ln(treatment/control); LS independent-group sampling variance' else 'Treatment minus control; LS independent-group sampling variance',
    effect_check_max_abs_difference = difference, models = models, leave_one_study = leave_out,
    analyst_context = analyst_context, synthetic_demonstration = synthetic,
    warnings = as.list(warnings), limitations = c('One independent comparison per study per scenario; study identity and eligibility are analyst declarations.',
      'Source pins and arithmetic validation do not certify experimental independence, missingness or unit comparability.',
      'No paired/clustered/shared-control joint model, publication-bias test, moderator analysis or automatic scientific approval.'),
    versions = list(R = R.version.string, metafor = as.character(utils::packageVersion('metafor')), jsonlite = as.character(utils::packageVersion('jsonlite'))))
  if (dependent_mode) result$limitations <- c(
    'Only evidenced independent treatment arms and same-time identical shared controls are supported; V is indexed by effect identity.',
    'Independent study count is declared and source-checked, not inferred from DOI or effect rows.',
    'Multilevel t df uses independent studies minus one; it is not a general small-sample guarantee, KH adjustment or cluster-robust inference.',
    'Paired/blocked within-contrast and repeated-time covariance, moderator/bias analysis and automatic scientific approval remain unsupported.')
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
  plot_devices('forest', function() {
    if (!nrow(main_data)) { plot.new(); text(.5, .5, 'No eligible effects'); return(invisible(NULL)) }
    intervals <- c(main_data$yi-qnorm(.975)*sqrt(main_data$vi), main_data$yi+qnorm(.975)*sqrt(main_data$vi))
    if (main_model$status == 'pooled') intervals <- c(intervals, main_model$ci_lower, main_model$ci_upper)
    bounds <- range(c(0, intervals)); span <- max(diff(bounds), .05)
    metafor::forest(main_data$yi, vi = main_data$vi,
      slab = if (dependent_mode) paste(main_data$study_id, main_data$comparison_id, sep = ' / ') else main_data$study_id,
      xlab = if (config$question$measure == 'ROM') 'Log response ratio (treatment / control)' else paste('Mean difference (', config$question$unit, ')'),
      alim = bounds + c(-.05, .05)*span, xlim = bounds + c(-.8, .7)*span,
      ylim = c(-3, nrow(main_data)+3), header = c(if (dependent_mode) 'Study / contrast: pointwise 95% CI' else 'Study: pointwise 95% CI', 'Effect [95% CI]'),
      refline = 0, cex = .85)
    if (main_model$status == 'pooled') {
      metafor::addpoly(x = main_model$estimate, ci.lb = main_model$ci_lower, ci.ub = main_model$ci_upper,
                      row = -1, mlab = if (main_model$test == 'knha') 'REML pooled: Knapp-Hartung 95% CI' else 'REML multilevel: t CI with independent-study df', cex = .8)
    }
    title(main = paste(config$question$outcome, '-', first$id), sub = if (synthetic) 'SYNTHETIC DEMONSTRATION - not empirical evidence' else 'Selected contrasts; original values and assumptions retained in the input data')
  })
  plot_devices('sensitivity', function() {
    rows <- Filter(function(x) is.finite(x$estimate) && is.finite(x$ci_lower) && is.finite(x$ci_upper), models)
    if (!length(rows)) { plot.new(); text(.5, .5, 'No estimable scenarios'); return(invisible(NULL)) }
    low <- vapply(rows, function(x) x$ci_lower, numeric(1)); high <- vapply(rows, function(x) x$ci_upper, numeric(1))
    y <- rev(seq_along(rows))
    par(mar = c(5, 12, 4, 2))
    plot(vapply(rows, function(x) x$estimate, numeric(1)), y, xlim = range(c(0, low, high)),
         ylim = c(.5, length(rows)+.5), yaxt = 'n', ylab = '', xlab = if (config$question$measure == 'ROM') 'Log response ratio with 95% CI' else paste('Mean difference with 95% CI (', config$question$unit, ')'),
         pch = 19, main = paste(if (synthetic) 'SYNTHETIC:' else '', config$question$outcome, '- declared sensitivity scenarios'))
    segments(low, y, high, y)
    axis(2, at = y, labels = vapply(rows, function(x) paste0(gsub('_', ' ', x$scenario_id), '\n', if (x$status == 'pooled') x$method else 'Individual', ' (k=', x$k, ')'), character(1)), las = 1, cex.axis = .75)
    abline(v = 0, lty = 2, col = '#64748b')
    mtext(if (dependent_mode) 'Covariance-aware GLS/multilevel models; study counts and inference are detailed in models.csv.' else
      'Pooled REML: Knapp-Hartung; FE: common-effect. Individual: pointwise normal approximation, no pooled fit.', side = 1, line = 3.5, cex = .7)
  }, height = max(5, length(models)*.35+2))
  report <- c('# Executed ecological meta-analysis', '', config$question$text, '',
    paste('Outcome:', config$question$outcome, '; unit:', config$question$unit, '; measure:', config$question$measure),
    result$effect_definition, '', '## Model results', '')
  for (row in models) report <- c(report, sprintf('- %s / %s: %s; k=%d; test=%s; df=%s; estimate=%s; 95%% CI=[%s, %s]. %s', row$scenario_id, row$method, row$status, row$k,
    row$test, format(row$df), format(row$estimate, digits = 6), format(row$ci_lower, digits = 6), format(row$ci_upper, digits = 6), row$reason))
  report <- c(report, '', '## Warnings and interpretation', '', paste('-', c(warnings, result$limitations)), '',
    'Study/alternative selections, source interpretation, risk of bias and eligibility must be read alongside the research workbook. No automatic human approval is implied.')
  report <- c(report, '', '## Declared analyst assumptions and risks (not author-reported facts)', '')
  for (context in analyst_context) report <- c(report, paste('###', context$comparison_id),
    paste('- Assumption:', unlist(context$assumptions)), paste('- Risk:', unlist(context$risks)), '')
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
