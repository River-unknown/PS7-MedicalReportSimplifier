# AI-Powered Medical Report Simplifier

This project implements a backend service using the Gemini API and Python Flask to automatically process medical reports and generate patient-friendly explanations. The architecture enforces structured data flow and attempts to maintain data integrity across the OCR, normalization, and summarization pipeline.

## System Architecture and Workflow

The service operates as a sequential, microservice-inspired pipeline orchestrated by a monolithic Flask backend. All data transformations use Pydantic schemas for input/output validation, demonstrating adherence to API contracts.

| Step | Focus         | AI Technique / Tooling                   | Notes / Caveats                                                                                                                             |
| ---- | ------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| 1    | Extraction    | OCR & Text Cleanup using Gemini (Vision) | Relies on generative text for minor typo corrections, which can introduce non-deterministic errors.                                         |
| 2    | Normalization | Structured Gemini Output with Pydantic   | Reference ranges use a static, hardcoded dictionary that may not account for patient-specific variables like age or sex.                    |
| 3    | Summarization | Simplification & Guardrails              | Uses basic prompts for safety but lacks a formal check for hallucinated tests; summaries may proceed even if data integrity is compromised. |

## Setup and Deployment

### 1. Prerequisites

* Python 3.9+
* Packages: `google-genai`, `flask`, `pydantic`, `Pillow`
* ngrok (for local testing)

### 2. Setup Instructions

Clone the repository and install dependencies:

```bash
git clone https://github.com/River-unknown/PS7-MedicalReportSimplifier
cd PS7-MedicalReportSimplifier
pip install -r requirements.txt
```

#### API Key Configuration

For local development, set your API key as an environment variable:

```bash
export GEMINI_API_KEY='YOUR_KEY_HERE'
```

> ⚠️ This approach works for testing but is not recommended for production.

### 3. Run the Backend Service

```bash
python app.py
```

* Server will start at: `http://127.0.0.1:5000`

### 4. Local Demonstration

To expose the local service for testing:

```bash
ngrok http 5000
```

## API Endpoint Usage

The service exposes a single POST endpoint: `/simplify`.

### Example 1: Text Input (Form Data)

| Method | URL                                 | Body Type             | Key          | Value                                                   |
| ------ | ----------------------------------- | --------------------- | ------------ | ------------------------------------------------------- |
| POST   | `https://[YOUR_NGROK_URL]/simplify` | x-www-form-urlencoded | `text_input` | `CBC: Hemoglobin 10.2 g/dL (Low), WBC 11200 /uL (High)` |

### Example 2: Image Input (File Upload)

| Method | URL                                 | Body Type | Key           | Value         |
| ------ | ----------------------------------- | --------- | ------------- | ------------- |
| POST   | `https://[YOUR_NGROK_URL]/simplify` | form-data | `image_input` | `@report.png` |

## Expected Output Structure

The service returns a combined JSON object following the Pydantic schema. Note that some normalizations may not fully account for patient-specific factors:

```json
{
  "tests": [
    {"name":"Hemoglobin","value":10.2,"unit":"g/dL","status":"low","ref_range":{"low":12.0,"high":15.0}},
    {"name":"WBC","value":11200,"unit":"/uL","status":"high","ref_range":{"low":4000,"high":11000}}
  ],
  "summary": "Low hemoglobin and high white blood cell count.",
  "status":"ok"
}

```
