"""FastAPI routes for predictions, account access, and opt-in report storage."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import logging
import math
from typing import Any, AsyncIterator

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import DESCENDING
from pymongo.database import Database

from api.auth import auth_router, get_current_user, get_optional_user
from api.database import get_db
from api.schemas import PredictionResponse, UserInput
from src.predict import full_prediction, load_artifacts

logger = logging.getLogger(__name__)


# Load the unchanged prediction artifacts once when the API process starts.
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load model files once and share them with prediction requests."""
    model, preprocessor = load_artifacts()
    app.state.model = model
    app.state.preprocessor = preprocessor
    yield


# Create the API and declare which browser apps may call it.
app = FastAPI(title="OralGuard API", version="1.0.0", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:5175",
        "http://127.0.0.1:5173",
        "https://oral-guard-ai-657b.vercel.app",
        "https://oral-guard-ai-ruddy.vercel.app",
    ],
    allow_origin_regex=r"https://oral-guard-[a-zA-Z0-9-]+-janhvi-pareeks-projects\.vercel\.app",
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth_router)


# Return basic API metadata for a simple connectivity check.
@app.get("/")
def root() -> dict[str, str]:
    """Describe the API and point to its documentation."""
    return {"message": "Welcome to OralGuard API", "docs": "/docs", "version": "1.0.0"}


# Report API health without requiring MongoDB or an account.
@app.get("/health")
def health() -> dict[str, Any]:
    """Return service health and model class metadata."""
    return {"status": "ok", "model": "OralGuard v1.0", "classes": ["Low", "Medium", "High"]}


# Match the existing frontend's five category scores for stored reports.
def _category_scores(inputs: dict[str, Any]) -> dict[str, float]:
    """Summarize input values into the same five scores used by the UI."""
    symptom_total = sum(
        int(inputs.get(field, 0))
        for field in (
            "mouth_ulcers",
            "white_patches",
            "mouth_pain",
            "difficulty_swallowing",
            "swelling_lumps",
            "voice_change",
        )
    )
    habit_total = (
        int(inputs.get("smoking", 0))
        + int(inputs.get("vaping", 0))
        + int(inputs.get("alcohol", 0))
        + int(inputs.get("gutka_paan", 0)) * 2
        + int(inputs.get("passive_smoking", 0))
    )
    hygiene_raw = 10 - (
        (
            int(inputs.get("brushing_freq", 2)) * 2
            + int(inputs.get("oral_hygiene_score", 3))
            + int(inputs.get("flossing", 0))
            + int(inputs.get("mouthwash", 0))
        )
        / 10
        * 10
    )
    lifestyle_raw = (
        int(inputs.get("stress_level", 5)) / 10
        + (1 - (float(inputs.get("sleep_hours", 7)) - 4) / 5)
    ) / 2 * 10
    medical_raw = (
        int(inputs.get("family_history", 0)) * 3
        + int(inputs.get("diabetes", 0)) * 2
        + int(inputs.get("hpv_known", 0))
    ) / 6 * 10

    # Round scores the same way as JavaScript's Math.round in the frontend.
    def rounded_score(value: float) -> float:
        return math.floor(value * 10 + 0.5) / 10

    return {
        "Symptoms": min(10, rounded_score(symptom_total / 12 * 10)),
        "Habits": min(10, rounded_score(habit_total / 8 * 10)),
        "Hygiene": max(0, min(10, rounded_score(hygiene_raw))),
        "Lifestyle": max(0, min(10, rounded_score(lifestyle_raw))),
        "Medical": min(10, rounded_score(medical_raw)),
    }


# Convert MongoDB identifiers and timestamps into JSON-friendly values.
def _serialize_assessment(
    document: dict[str, Any],
    include_details: bool = True,
) -> dict[str, Any]:
    """Return safe report fields with Mongo ids and UTC times converted to strings."""
    created_at = document["created_at"]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    assessment = {
        "id": str(document["_id"]),
        "created_at": created_at.astimezone(timezone.utc).isoformat().replace(
            "+00:00", "Z"
        ),
        "risk_level": document["risk_level"],
        "confidence": document["confidence"],
        "category_scores": document["category_scores"],
    }
    if include_details:
        assessment["top_factors"] = document.get("top_factors", [])
        assessment["inputs"] = document.get("inputs", {})
    return assessment


# Save one report only after the signed-in user explicitly opts in.
def _save_assessment_report(
    database: Database[Any],
    user_id: ObjectId,
    inputs: dict[str, Any],
    prediction: PredictionResponse,
) -> str:
    """Insert a single prediction report and return its MongoDB id."""
    # Health data is sensitive and may only be stored when the signed-in user explicitly opts in.
    if database["users"].find_one({"_id": user_id}, {"_id": 1}) is None:
        raise ValueError("The account associated with this token no longer exists.")
    document = {
        "user_id": user_id,
        "created_at": datetime.now(timezone.utc),
        "risk_level": prediction.risk,
        "confidence": prediction.probability,
        "category_scores": _category_scores(inputs),
        "top_factors": prediction.top_factors,
        "inputs": inputs,
    }
    return str(database["assessments"].insert_one(document).inserted_id)


# Predict for guests or signed-in users; database failures never discard predictions.
@app.post(
    "/predict",
    response_model=PredictionResponse,
    response_model_exclude_unset=True,
)
def predict_risk(
    user_input: UserInput,
    save_to_account: bool = Query(default=False),
    current_user: dict[str, Any] | None = Depends(get_optional_user),
) -> PredictionResponse:
    """Run the existing model, then save only if an authenticated user opts in."""
    try:
        prediction = PredictionResponse(
            **full_prediction(
                user_input.model_dump(),
                model=app.state.model,
                preprocessor=app.state.preprocessor,
            )
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    if current_user is not None and save_to_account:
        try:
            saved_id = _save_assessment_report(
                get_db(),
                current_user["_id"],
                user_input.model_dump(),
                prediction,
            )
            prediction = prediction.model_copy(update={"saved_id": saved_id})
        except Exception:
            logger.warning(
                "The prediction completed, but its opted-in report could not be saved."
            )
            prediction = prediction.model_copy(update={"save_error": True})
    return prediction


# Parse an assessment id safely and scope the lookup to the current account.
def _find_user_assessment(
    database: Database[Any],
    user_id: ObjectId,
    assessment_id: str,
) -> dict[str, Any]:
    """Find a report only when its Mongo id and owner both match."""
    try:
        object_id = ObjectId(assessment_id)
    except InvalidId as exc:
        raise HTTPException(status_code=404, detail="Assessment not found.") from exc
    document = database["assessments"].find_one(
        {"_id": object_id, "user_id": user_id}
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return document


# List a user's saved reports, newest first, without exposing other accounts.
@app.get("/assessments")
def list_assessments(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Return only this user's brief report summaries in newest-first order."""
    cursor = (
        get_db()["assessments"]
        .find(
            {"user_id": current_user["_id"]},
            {
                "_id": 1,
                "created_at": 1,
                "risk_level": 1,
                "confidence": 1,
                "category_scores": 1,
            },
        )
        .sort("created_at", DESCENDING)
    )
    return [_serialize_assessment(document, include_details=False) for document in cursor]


# Return the complete report only when it belongs to the signed-in user.
@app.get("/assessments/{assessment_id}")
def get_assessment(
    assessment_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return one report after checking that the current user owns it."""
    document = _find_user_assessment(
        get_db(), current_user["_id"], assessment_id
    )
    return _serialize_assessment(document)


# Delete one report only if its id and owner both match.
@app.delete("/assessments/{assessment_id}")
def delete_assessment(
    assessment_id: str,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, int]:
    """Delete one report after confirming its owner."""
    database = get_db()
    _find_user_assessment(database, current_user["_id"], assessment_id)
    result = database["assessments"].delete_one(
        {"_id": ObjectId(assessment_id), "user_id": current_user["_id"]}
    )
    return {"deleted_count": result.deleted_count}


# Remove every saved report owned by the signed-in account.
@app.delete("/me/data")
def delete_my_assessments(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, int]:
    """Delete this user's reports while leaving their account intact."""
    result = get_db()["assessments"].delete_many(
        {"user_id": current_user["_id"]}
    )
    return {"deleted_count": result.deleted_count}


# Remove the account and all its saved reports.
@app.delete("/me")
def delete_my_account(
    current_user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, int]:
    """Delete the current user's reports first, then delete the account."""
    database = get_db()
    deleted_assessments = database["assessments"].delete_many(
        {"user_id": current_user["_id"]}
    )
    database["users"].delete_one({"_id": current_user["_id"]})
    return {
        "deleted_assessments": deleted_assessments.deleted_count,
        "deleted_account": 1,
    }


# Keep the existing direct-run development entry point.
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
