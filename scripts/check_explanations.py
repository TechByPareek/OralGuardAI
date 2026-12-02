from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.predict import RAW_FEATURES, explain, full_prediction, load_artifacts


ZERO_MEANS_ABSENT = {
    "smoking",
    "vaping",
    "alcohol",
    "gutka_paan",
    "passive_smoking",
    "mouth_ulcers",
    "white_patches",
    "mouth_pain",
    "difficulty_swallowing",
    "swelling_lumps",
    "voice_change",
    "family_history",
    "hpv_known",
    "diabetes",
}
ABSENT_TEXT_VALUES = {"never", "no", "none", "not exposed"}


def make_profile(**overrides: Any) -> dict[str, Any]:
    profile = {
        "age_group": "21-23",
        "gender": "Female",
        "occupation": "Undergraduate Student",
        "location": "Delhi",
        "smoking": 0,
        "vaping": 0,
        "alcohol": 0,
        "gutka_paan": 0,
        "substance_duration": "Never",
        "brushing_freq": 2,
        "dental_visits": "sixmonthly",
        "oral_hygiene_score": 5,
        "mouth_ulcers": 0,
        "white_patches": 0,
        "mouth_pain": 0,
        "difficulty_swallowing": 0,
        "swelling_lumps": 0,
        "voice_change": 0,
        "stress_level": 2,
        "sleep_hours": 8.0,
        "family_history": 0,
        "hpv_known": 0,
        "diabetes": 0,
        "passive_smoking": 0,
        "flossing": 1,
        "mouthwash": 1,
        "processed_food": "low",
        "sugary_drinks": "low",
        "fruit_veg_intake": "high",
    }
    profile.update(overrides)
    if set(profile) != set(RAW_FEATURES):
        raise AssertionError("The test profile does not match the model's raw features.")
    return profile


def is_absence_answer(feature: str, value: Any) -> bool:
    if feature not in ZERO_MEANS_ABSENT:
        return False
    try:
        if float(value) == 0:
            return True
    except (TypeError, ValueError):
        pass
    return isinstance(value, str) and value.strip().casefold() in ABSENT_TEXT_VALUES


def main() -> None:
    model, preprocessor = load_artifacts()
    assert list(preprocessor.feature_names_in_) == RAW_FEATURES, (
        "Inference raw feature order differs from the saved preprocessor."
    )
    assert model.n_features_in_ == len(preprocessor.get_feature_names_out()), (
        "Saved model feature count differs from the preprocessor output."
    )

    profiles = [
        (
            "all-healthy",
            make_profile(),
        ),
        (
            "heavy-smoker-gutka-symptoms",
            make_profile(
                smoking=2,
                vaping=2,
                alcohol=2,
                gutka_paan=1,
                passive_smoking=1,
                brushing_freq=0,
                dental_visits="never",
                oral_hygiene_score=1,
                mouth_ulcers=2,
                white_patches=2,
                mouth_pain=2,
                difficulty_swallowing=2,
                swelling_lumps=2,
                voice_change=2,
                stress_level=9,
                sleep_hours=4.5,
                family_history=1,
                flossing=0,
                mouthwash=0,
                processed_food="high",
                sugary_drinks="high",
                fruit_veg_intake="low",
            ),
        ),
        (
            "mixed",
            make_profile(
                age_group="24-27",
                smoking=1,
                alcohol=1,
                brushing_freq=1,
                dental_visits="yearly",
                oral_hygiene_score=3,
                mouth_ulcers=1,
                white_patches=0,
                mouth_pain=1,
                difficulty_swallowing=0,
                swelling_lumps=0,
                voice_change=0,
                stress_level=6,
                sleep_hours=6.0,
                passive_smoking=1,
                flossing=0,
                processed_food="medium",
                sugary_drinks="high",
                fruit_veg_intake="medium",
            ),
        ),
        (
            "reported-never-smoking-zero-symptoms",
            make_profile(
                age_group="18-20",
                smoking=0,
                vaping=0,
                alcohol=0,
                gutka_paan=0,
                substance_duration="Never",
                brushing_freq=2,
                dental_visits="yearly",
                oral_hygiene_score=3,
                mouth_ulcers=0,
                white_patches=0,
                mouth_pain=0,
                difficulty_swallowing=0,
                swelling_lumps=0,
                voice_change=0,
                stress_level=5,
                sleep_hours=7.0,
                family_history=0,
                hpv_known=0,
                diabetes=0,
                passive_smoking=0,
                flossing=0,
                mouthwash=0,
                processed_food="medium",
                sugary_drinks="medium",
                fruit_veg_intake="medium",
            ),
        ),
        (
            "absent-risk-factors-and-protective-habits",
            make_profile(
                smoking=0,
                vaping=0,
                alcohol=0,
                gutka_paan=0,
                passive_smoking=0,
                substance_duration="Never",
                mouth_ulcers=0,
                white_patches=0,
                mouth_pain=0,
                difficulty_swallowing=0,
                swelling_lumps=0,
                voice_change=0,
                family_history=0,
                hpv_known=0,
                diabetes=0,
                flossing=0,
                mouthwash=0,
                dental_visits="never",
                brushing_freq=0,
                oral_hygiene_score=1,
            ),
        ),
    ]

    protective_profile_name = "absent-risk-factors-and-protective-habits"
    protective_feature_names = {
        "flossing",
        "mouthwash",
        "brushing_freq",
        "dental_visits",
    }

    for name, profile in profiles:
        result = full_prediction(profile, model=model, preprocessor=preprocessor)
        assert set(result) == {
            "risk",
            "probability",
            "top_factors",
            "recommendations",
            "disclaimer",
        }, f"{name}: prediction response fields changed."
        assert len(result["top_factors"]) <= 10, (
            f"{name}: prediction returned more than 10 explanation factors."
        )
        increasing_count = sum(
            factor["direction"] == "increases risk"
            for factor in result["top_factors"]
        )
        decreasing_count = sum(
            factor["direction"] == "decreases risk"
            for factor in result["top_factors"]
        )
        print(f"\n{name}: risk={result['risk']}, probability={result['probability']:.2f}")
        print(
            f"  Factors: {len(result['top_factors'])} total "
            f"({increasing_count} increase, {decreasing_count} decrease)"
        )
        for factor in result["top_factors"]:
            assert {"feature", "display_name", "impact", "direction"}.issubset(factor)
            assert "user_value" in factor, f"{name}: factor is missing its input value."
            print(
                f"  {factor['display_name']}: {factor['impact']:.2f} "
                f"({factor['direction']}; input={factor['user_value']})"
            )
            if factor["direction"] == "increases risk":
                assert not is_absence_answer(
                    factor["feature"], profile[factor["feature"]]
                ), (
                    f"{name}: {factor['feature']}={profile[factor['feature']]!r} "
                    "was incorrectly labeled as increasing risk."
                )
            if factor["feature"] in ZERO_MEANS_ABSENT and is_absence_answer(
                factor["feature"], profile[factor["feature"]]
            ):
                assert factor["user_value"] != "None", (
                    f"{name}: {factor['feature']} has an unreadable absent value."
                )

        if name in {"all-healthy", "reported-never-smoking-zero-symptoms"}:
            assert decreasing_count >= 3, (
                f"{name}: expected at least 3 decreasing-risk factors, "
                f"found {decreasing_count}."
            )

        if name == protective_profile_name:
            class CaptureWarnings(logging.Handler):
                def __init__(self) -> None:
                    super().__init__(level=logging.WARNING)
                    self.messages: list[str] = []

                def emit(self, record: logging.LogRecord) -> None:
                    self.messages.append(record.getMessage())

            capture = CaptureWarnings()
            prediction_logger = logging.getLogger("src.predict")
            prediction_logger.addHandler(capture)
            try:
                ranked_factors = explain(
                    profile,
                    model=model,
                    preprocessor=preprocessor,
                    limit=None,
                )
            finally:
                prediction_logger.removeHandler(capture)

            factor_by_name = {
                factor["feature"]: factor for factor in ranked_factors
            }
            missing_features = protective_feature_names - factor_by_name.keys()
            assert not missing_features, (
                "Full ranked SHAP factors omitted expected protective habits: "
                f"{sorted(missing_features)}"
            )
            for feature in protective_feature_names:
                factor = factor_by_name[feature]
                assert factor["direction"] in {"increases risk", "decreases risk"}
                assert factor["user_value"] not in {"None", ""}
                assert not any(
                    message.startswith(
                        f"Suppressing contradictory positive SHAP factor {feature}="
                    )
                    for message in capture.messages
                ), f"{feature} unexpectedly logged a suppression warning."

            print("\nFull ranked factors for absent-risk-factors-and-protective-habits:")
            for rank, factor in enumerate(ranked_factors, start=1):
                print(
                    f"  {rank}. {factor['display_name']}: {factor['impact']:.2f} "
                    f"({factor['direction']}; input={factor['user_value']})"
                )
            print(
                "  Protective-habit check: flossing, mouthwash, brushing frequency, "
                "and dental visits are present with SHAP directions and no "
                "suppression warnings."
            )


if __name__ == "__main__":
    main()
