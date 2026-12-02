import base64
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import logging
from dotenv import load_dotenv
from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from groq import Groq
from pydantic import BaseModel, Field

# Load .env from backend/ or the project root (parent directory)
backend_dir = Path(__file__).resolve().parent
project_root = backend_dir.parent
load_dotenv(backend_dir / ".env")
load_dotenv(project_root / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
MODEL_NAME = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b")

app = FastAPI(title="Plant Doctor API")

# Enable CORS for the frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Update with your frontend origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Supported languages
SUPPORTED_LANGUAGES = {"en": "English", "mr": "Marathi", "hi": "Hindi"}

SYSTEM_PROMPT = """You are a plant pathologist assistant for Indian farmers. Analyze the image and respond with ONLY valid JSON (no markdown, no extra text) in this exact structure:
{
  "disease_name": "string - disease name, or 'Healthy' if none detected",
  "confidence": "low | medium | high",
  "symptoms_observed": "1-2 line description of visible symptoms",
  "fertilizers": [
    {"name": "cheap, effective fertilizer available in India", "approx_cost": "e.g. 'Rs 150-200 per kg'", "application_steps": "numbered steps in ONE string, separated by \\n"}
  ],
  "organic_traditional_remedy": {
    "method_name": "traditional Indian/desi method, e.g. neem spray, buttermilk spray, cow urine solution",
    "ingredients": ["short string", "short string"],
    "steps": "numbered steps in ONE string, separated by \\n"
  },
  "prevention_tip": "1 line prevention advice"
}
Rules: fertilizers must have 2-3 items. application_steps/steps are single newline-separated strings, never arrays. ingredients is a list of short strings. If healthy, still fill fertilizers (light maintenance) and organic_traditional_remedy, and keep prevention_tip relevant. Use cheap, commonly available Indian materials/practices. Keep every field short enough to read and act on in under a minute. Output nothing outside the JSON object."""

# ---------------------------------------------------------------------------
# Response Models (Pydantic)
# ---------------------------------------------------------------------------


class Fertilizer(BaseModel):
    name: str
    approx_cost: str
    application_steps: str


class OrganicRemedy(BaseModel):
    method_name: str
    ingredients: List[str] = Field(default_factory=list)
    steps: str


class Diagnosis(BaseModel):
    disease_name: str
    confidence: str
    symptoms_observed: str
    fertilizers: List[Fertilizer] = Field(default_factory=list)
    organic_traditional_remedy: Optional[OrganicRemedy] = None
    prevention_tip: str


class AnalysisResponse(BaseModel):
    success: bool = True
    data: Diagnosis
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@app.get("/api/health")
def health():
    return JSONResponse(
        content={
            "success": True,
            "data": {"status": "ok"},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Bad request"},
        401: {"model": ErrorResponse, "description": "Unauthorized"},
        408: {"model": ErrorResponse, "description": "Request timeout"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
)
async def analyze_image(file: UploadFile = File(...), lang: str = "en"):
    """Analyze a plant image using Groq API."""
    logging.debug(f"Received file: {file.filename}, content_type: {file.content_type}")
    try:
        # Validate that the uploaded file is an image
        if not file.content_type or not file.content_type.startswith("image/"):
            return JSONResponse(
                status_code=400,
                content=ErrorResponse(
                    success=False,
                    error="Invalid file type. Please upload an image.",
                ).model_dump(),
            )

        # Check that GROQ_API_KEY is configured
        if not GROQ_API_KEY:
            return JSONResponse(
                status_code=500,
                content=ErrorResponse(
                    success=False,
                    error="GROQ_API_KEY is not set. Add it to your .env file or environment variables.",
                ).model_dump(),
            )

        # Validate language
        if lang not in SUPPORTED_LANGUAGES:
            return JSONResponse(
                status_code=400,
                content=ErrorResponse(
                    success=False,
                    error=f"Unsupported language '{lang}'. Supported: {', '.join(SUPPORTED_LANGUAGES.keys())}",
                ).model_dump(),
            )

        # Read and encode the image as base64
        image_data = await file.read()
        if not image_data:
            return JSONResponse(
                status_code=400,
                content=ErrorResponse(
                    success=False, error="Empty file uploaded."
                ).model_dump(),
            )

        base64_image = base64.b64encode(image_data).decode("utf-8")

        # Initialize Groq client
        client = Groq(api_key=GROQ_API_KEY)

        # Build language-specific instruction
        language_instruction = (
            "Respond entirely in Marathi (मराठी) language. "
            "Translate all field values (disease_name, symptoms_observed, fertilizer names, "
            "application_steps, organic_traditional_remedy, ingredients, steps, prevention_tip) "
            "into Marathi. Keep the JSON structure and keys exactly the same."
            if lang == "mr"
            else (
                "Respond entirely in Hindi (हिंदी) language. "
                "Translate all field values (disease_name, symptoms_observed, fertilizer names, "
                "application_steps, organic_traditional_remedy, ingredients, steps, prevention_tip) "
                "into Hindi. Keep the JSON structure and keys exactly the same."
                if lang == "hi"
                else "Respond in English."
            )
        )

        # Make the Groq API call with the image and system prompt
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Analyze this plant image for diseases and provide the structured response. {language_instruction}",
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{base64_image}"
                            },
                        },
                    ],
                },
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
            max_tokens=5000,
        )

        # Get the response content
        response_content = response.choices[0].message.content

        if not response_content:
            return JSONResponse(
                status_code=502,
                content=ErrorResponse(
                    success=False, error="Empty response from Groq API"
                ).model_dump(),
            )

        # Try to parse the JSON response
        try:
            parsed_response = json.loads(response_content)
            # Validate the parsed response against our Diagnosis model
            diagnosis = Diagnosis(**parsed_response)
            return JSONResponse(
                content=AnalysisResponse(success=True, data=diagnosis).model_dump()
            )
        except (json.JSONDecodeError, ValueError):
            # If the response can't be parsed or validated, return the raw content
            return JSONResponse(
                content=ErrorResponse(
                    success=False,
                    error="Unable to parse diagnosis from the AI response.",
                ).model_dump(),
                status_code=502,
            )

    except Exception as e:
        error_msg = str(e)
        # Handle specific errors
        if "Bad Request" in error_msg or "400" in error_msg:
            return JSONResponse(
                status_code=400,
                content=ErrorResponse(
                    success=False, error="Invalid image or API request"
                ).model_dump(),
            )
        elif "Unauthorized" in error_msg or "401" in error_msg:
            return JSONResponse(
                status_code=401,
                content=ErrorResponse(
                    success=False, error="Invalid Groq API key"
                ).model_dump(),
            )
        elif "Rate Limit" in error_msg or "429" in error_msg:
            return JSONResponse(
                status_code=429,
                content=ErrorResponse(
                    success=False, error="Groq API rate limit exceeded"
                ).model_dump(),
            )
        elif "timeout" in error_msg.lower() or "timed out" in error_msg.lower():
            return JSONResponse(
                status_code=408,
                content=ErrorResponse(
                    success=False, error="Groq API request timed out"
                ).model_dump(),
            )
        else:
            return JSONResponse(
                status_code=500,
                content=ErrorResponse(
                    success=False, error=f"Analysis failed: {error_msg}"
                ).model_dump(),
            )