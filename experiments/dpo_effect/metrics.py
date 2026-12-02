"""Preference accuracy and paired uncertainty without training dependencies."""

import math
import random
import statistics


def completion_positions(prompt_length, completion_length):
    """Logit positions predicting completion tokens; prompt tokens are unscored."""
    if prompt_length < 1 or completion_length < 1:
        raise ValueError("A prompt and completion must each contain tokens")
    return range(prompt_length - 1, prompt_length + completion_length - 1)


def preference_score(policy_chosen, policy_rejected, reference_chosen, reference_rejected, beta):
    if beta <= 0 or not all(math.isfinite(value) for value in (
            policy_chosen, policy_rejected, reference_chosen, reference_rejected, beta)):
        raise ValueError("Log probabilities must be finite and beta positive")
    margin = beta * ((policy_chosen - reference_chosen) - (policy_rejected - reference_rejected))
    return {"margin": margin, "score": 1.0 if margin > 0 else 0.0 if margin < 0 else 0.5}


def quantile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def aggregate(paired, *, resamples=10000, seed=1729):
    if len(paired) < 3 or len({row["seed"] for row in paired}) != len(paired):
        raise ValueError("At least three distinct paired seeds are required")
    if resamples < 1:
        raise ValueError("Bootstrap resamples must be positive")
    differences = []
    for row in paired:
        old, new = row["original_accuracy"], row["registry_flipped_accuracy"]
        if not (0 <= old <= 1 and 0 <= new <= 1):
            raise ValueError("Accuracies must be in [0, 1]")
        differences.append(new - old)
    rng = random.Random(seed)
    samples = [statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(resamples)]
    interval = [quantile(samples, 0.025), quantile(samples, 0.975)]
    return {"seeds": len(paired), "paired": paired, "mean_accuracy_difference": statistics.mean(differences),
            "ci95": interval, "method": "paired-seed percentile bootstrap", "bootstrap_resamples": resamples,
            "bootstrap_seed": seed, "clear_effect_in_this_run": interval[0] > 0 or interval[1] < 0,
            "limitation": "With three seeds this interval is coarse and may under-cover. It describes seed variability, not benchmark sampling uncertainty or generalization to other models."}
