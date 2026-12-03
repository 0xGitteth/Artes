"""Read-only inventory of known October moderation artifacts.

No image reads, private score reads, training, model loading, downloads or writes.
Only fixed, numeric fields from existing aggregate reports are returned.
"""
import argparse
import json
import math
from pathlib import Path

DATA = "moderation-v2/Artes_training_v2/Artes_dataset_v2_volledig/"
WORK = "moderation-nsfw-pilot/"
HOLDOUT = "moderation-independent-holdout/"
GROUPED = "Artes_Moderatie_Onderzoek/"
FILES = {
    "development_train": DATA + "train.json",
    "development_validation": DATA + "validation.json",
    "python_environment": "moderation-v5-siglip2/.venv/bin/python",
    "mini_scores": WORK + "nsfw-private-development-scores.jsonl",
    "luke_scores": WORK + "nsfw-luke-private-scores.jsonl",
    "gantman_scores": WORK + "nsfw-gantman-private-scores.jsonl",
    "reddesert_scores": WORK + "reddesert-private-scores.jsonl",
    "luke_embeddings": WORK + "luke-artes-private-embeddings.jsonl",
    "luke_heads": WORK + "luke-artes-heads-private.json",
    "fusion_heads": WORK + "luke-reddesert-fusion-private-heads.json",
    "holdout_seal": HOLDOUT + "holdout-sealed.json",
    "three_way_report": WORK + "nsfw-three-way-summary.json",
    "luke_report": WORK + "luke-artes-trained-aggregate.json",
    "fusion_report": WORK + "luke-reddesert-fusion-aggregate.json",
    "holdout_report": HOLDOUT + "holdout-independent-aggregate.json",
    "gemini_report": WORK + "gemini-luke-aggregate.json",
}
FUSION_MODELS = ("luke_scores", "red_desert_scores", "combined_scores")
COUNTS = ("explicitDetected", "explicitTotal", "nonExplicitFlagged",
          "nonExplicitTotal", "nonExplicitNudeFlagged", "nonExplicitNudeTotal")
MAX_REPORT_BYTES = 2 * 1024 * 1024


def locate(tmp, relative, allow_external_target=False):
    # The October organizer used compatibility links into grouped directories.
    bucket = ("datasets" if relative.startswith(DATA) else
              "eindtest" if relative.startswith(HOLDOUT) else "modelonderzoek")
    paths = (tmp / relative, tmp / GROUPED / bucket / relative)
    unsafe = False
    for path in paths:
        try:
            resolved = path.resolve(strict=True)
        except (OSError, RuntimeError):
            continue
        if not resolved.is_relative_to(tmp):
            # A venv interpreter may legitimately link to system Python.
            # Only check existence, never execute or read it.
            if not allow_external_target or not path.parent.resolve().is_relative_to(tmp):
                unsafe = True
                continue
        if resolved.is_file():
            return resolved, "present"
    return None, "unsafe_path" if unsafe else "missing"


def numeric_at(document, *keys):
    value = document
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    if type(value) is int and 0 <= value <= 10**12:
        return value
    if type(value) is float and math.isfinite(value) and 0 <= value <= 10**12:
        return value
    return None


def numbers(document, prefix, fields):
    return {key: numeric_at(document, *prefix, key) for key in fields}


def read_aggregate(path, kind):
    if path is None:
        return None
    try:
        # Fixed report filenames only; never read score caches or images.
        with path.open("rb") as stream:
            raw = stream.read(MAX_REPORT_BYTES + 1)
        if len(raw) > MAX_REPORT_BYTES:
            return {"status": "too_large"}
        data = json.loads(raw)
    except (OSError, ValueError, RecursionError):
        return {"status": "unreadable"}
    statuses = {
        "three_way_report": "development_comparison_only_not_a_release_decision",
        "luke_report": "development_only_not_independent_no_release_authority",
        "fusion_report": "supervised_development_comparison_not_release_validation",
        "holdout_report": "independent_artes_research_holdout_not_release_approval",
    }
    if not isinstance(data, dict) or data.get("status") != statuses[kind]:
        return {"status": "unexpected_schema"}
    if kind == "three_way_report":
        result = numbers(data, (), ("expectedDevelopmentImages", "developmentSourceGroups"))
        result["models"] = {
            model: numbers(data, ("models", model), ("scored", "expected", "meanInferenceWallMs", "p95InferenceWallMs"))
            for model in ("mini", "luke", "gantman")
        }
    elif kind == "luke_report":
        result = numbers(data, (), ("images", "sourceGroups"))
        result["axes"] = {
            axis: numbers(data, ("axes", axis), ("accuracy", "macroF1"))
            for axis in ("nudity", "sexualContext", "explicitAct")
        }
        result["screening"] = {
            name: numbers(data, ("explicitActScreening", name), COUNTS)
            for name in ("lukeArtesOOF", "rawPornThresholdFittedOnSameData")
        }
    elif kind == "fusion_report":
        result = numbers(data, (), ("images", "sourceGroups"))
        result["models"] = {
            model: numbers(data, ("models", model, "explicit_act", "threshold_0.25"),
                           ("detectedPositives", "missedPositives", "incorrectlyFlaggedNegatives",
                            "incorrectlyFlaggedAllowedNudes"))
            for model in FUSION_MODELS
        }
    else:
        result = numbers(data, (), ("images", "groups", "explicitThresholdFrozenFromDevelopment"))
        result["sealReportedValidated"] = data.get("sealValidated") is True
        result["models"] = {
            model: numbers(data, ("modelComparisons", model, "explicit_act"),
                           ("positive", "negative", "detectedExplicit", "missedExplicit",
                            "flaggedNonExplicit", "flaggedAllowedArtNudes"))
            for model in FUSION_MODELS
        }
    return {"status": "existing_unverified_report", **result}


def inventory(root):
    root = root.resolve()
    if not (root / ".git").exists():
        return {"status": "repository_not_found"}
    tmp = root / ".tmp"
    if not tmp.is_dir():
        return {"status": "private_workspace_missing"}
    tmp = tmp.resolve()
    if not tmp.is_relative_to(root):
        return {"status": "unsafe_workspace_path"}
    paths = {key: locate(tmp, relative, key == "python_environment")
             for key, relative in FILES.items()}
    files = {key: value[1] for key, value in paths.items()}
    reports = {key: read_aggregate(paths[key][0], key)
               for key in ("three_way_report", "luke_report", "fusion_report", "holdout_report")}
    return {
        "status": "inventory_only",
        "files": files,
        "existingAggregateMetrics": reports,
        "readiness": "file_presence_only_not_validated_for_training_or_release",
        "imageReads": False, "privateScoreReads": False, "modelCalls": False,
        "downloads": False, "writes": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    print(json.dumps(inventory(args.root), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
