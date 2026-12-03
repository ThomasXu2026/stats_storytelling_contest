# Run from the project root. Input is our team's cleaned CSV (see README).
args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 1)
sessions <- read.csv(args[1])
visitors <- c("New_Visitor", "Returning_Visitor")
stopifnot(nrow(sessions) == 12245, !anyNA(sessions),
          all(sessions$Revenue %in% 0:1), all(sessions$VisitorType %in% visitors))
sessions$VisitorType <- factor(sessions$VisitorType, levels = visitors)
sessions$Weekend <- factor(sessions$Weekend, levels = c(FALSE, TRUE))
sessions$Month <- relevel(factor(sessions$Month), "May")
traffic_counts <- table(sessions$TrafficType)
sessions$TrafficGroup <- factor(ifelse(
  traffic_counts[as.character(sessions$TrafficType)] < 100,
  "Other", as.character(sessions$TrafficType)
))

initial <- Revenue ~ Duration_Minutes * VisitorType + ProductRelated + Weekend
expanded <- update(initial, . ~ . + Administrative + Informational + ExitRates + Month + TrafficGroup)
logged <- update(expanded, . ~ . - Duration_Minutes * VisitorType + Log_Duration * VisitorType)
formulas <- list(M2 = initial, M3 = expanded, M4 = logged)
models <- lapply(formulas, glm, data = sessions, family = binomial())
duration <- c(M2 = "Duration_Minutes", M3 = "Duration_Minutes", M4 = "Log_Duration")

interaction_p <- function(name) {
  reduced_formula <- update(formulas[[name]],
    as.formula(paste(". ~ . -", paste(duration[[name]], "VisitorType", sep = ":"))))
  reduced <- glm(reduced_formula, data = sessions, family = binomial())
  anova(reduced, models[[name]], test = "Chisq")[2, "Pr(>Chi)"]
}

duration_contrast <- function(name, visitor, fit = models[[name]]) {
  profiles <- sessions[rep(1, 2), ]
  profiles$VisitorType <- factor(rep(visitor, 2), levels = visitors)
  profiles$Duration_Minutes <- c(10, 20)
  profiles$Log_Duration <- log1p(profiles$Duration_Minutes)
  design <- model.matrix(delete.response(terms(fit)), profiles, contrasts.arg = fit$contrasts)
  delta <- drop(design[2, ] - design[1, ])
  estimate <- sum(delta * coef(fit))
  se <- sqrt(drop(delta %*% vcov(fit) %*% delta))
  c(or = exp(estimate), lower = exp(estimate - 1.96 * se),
    upper = exp(estimate + 1.96 * se))
}

p <- vapply(names(models), interaction_p, numeric(1))
reference_tests <- read.csv("analysis/interaction_tests.csv")
reference_contrasts <- read.csv("analysis/contrast_table.csv")
stopifnot(isTRUE(all.equal(unname(p), reference_tests$p, tolerance = 1e-8)))
contrasts <- lapply(names(models), function(name) {
  t(vapply(visitors, function(visitor) duration_contrast(name, visitor), numeric(3)))
})
stopifnot(isTRUE(all.equal(
  unname(do.call(rbind, contrasts)),
  unname(as.matrix(reference_contrasts[c("OR", "Lower", "Upper")])), tolerance = 1e-8
)))
reference_fit <- read.csv("analysis/fit_metrics.csv")
stopifnot(isTRUE(all.equal(
  unname(vapply(models, AIC, numeric(1))), reference_fit$AIC[2:4], tolerance = 1e-8
)))
influence <- cooks.distance(models$M4)
reference_influence <- subset(read.csv("analysis/influence_summary.csv"), Model == "M4")
stopifnot(sum(influence > 4 / nrow(sessions)) == reference_influence$Flagged)
top_cases <- order(influence, decreasing = TRUE)
sensitivity_samples <- list(sessions, sessions[-top_cases[1], ],
                            sessions[-top_cases[1:5], ], unique(sessions))
sensitivity <- do.call(rbind, lapply(sensitivity_samples, function(sample) {
  fit <- glm(logged, data = sample, family = binomial())
  t(vapply(visitors, function(visitor) duration_contrast("M4", visitor, fit), numeric(3)))
}))
reference_sensitivity <- read.csv("analysis/sensitivity_contrasts.csv")
stopifnot(isTRUE(all.equal(
  unname(sensitivity), unname(as.matrix(reference_sensitivity[c("OR", "Lower", "Upper")])),
  tolerance = 1e-8
)))

summary <- do.call(rbind, lapply(visitors, function(visitor) {
  group <- subset(sessions, VisitorType == visitor)
  data.frame(visitor, sessions = nrow(group), purchases = sum(group$Revenue),
             mean_minutes = mean(group$Duration_Minutes))
}))
bins <- cut(sessions$Duration_Minutes, c(0, 5, 10, 20, 40, Inf),
            right = FALSE, include.lowest = TRUE)
counts <- table(bins, sessions$VisitorType)
sales <- xtabs(Revenue ~ bins + VisitorType, sessions)
print(summary)
print(c(sessions = nrow(sessions), purchases = sum(sessions$Revenue),
        conversion = mean(sessions$Revenue)))
print(p)
print(contrasts)
print(counts)
print(sales)
cat("Diagnostics agree with our team's saved CSVs.\n")

write.csv(summary, "analysis/cohorts.csv", row.names = FALSE)
band_labels <- c("0–<5", "5–<10", "10–<20", "20–<40", "40+")
band_data <- data.frame(
  band = rep(band_labels, length(visitors)),
  visitor = rep(visitors, each = length(band_labels)),
  sessions = as.vector(counts),
  purchases = as.vector(sales)
)
write.csv(band_data, "analysis/duration_bands.csv", row.names = FALSE)
