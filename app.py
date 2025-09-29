import os
import json
from flask import Flask, request, jsonify
from google import genai
from google.genai import types
from pydantic import ValidationError, BaseModel
from typing import List
from PIL import Image
import io

from schemas import (
    RawTest, NormalizedTestsOutput, SummaryOutput, FinalOutput, 
    NormalizedTest, RefRange
)

app = Flask(__name__)

try:
    client = genai.Client()
    MODEL_NAME = 'gemini-2.5-flash'
except Exception as e:
    print("FATAL: Gemini API client initialization failed. Is GEMINI_API_KEY set?")
    exit(1)

STATIC_REF_RANGES = {
    "Hemoglobin": {"low": 12.0, "high": 15.0}, 
    "WBC": {"low": 4000, "high": 11000}
}

def get_gemini_response(prompt: str, schema: BaseModel, contents: list):
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.1
            ),
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return {"status": "error", "message": str(e)}

def extract_text_from_image(image_file):
    try:
        img = Image.open(io.BytesIO(image_file.read()))
        prompt = (
            "You are an OCR Text Extractor. Extract the EXACT test names, values, units, and status "
            "(Low/High) from the image. Combine related parts onto single lines. "
            "Only output the raw strings, one per test result, and fix only the most obvious, common typos. "
            "The confidence score must be hardcoded to 0.80. "
        )
        raw_output = get_gemini_response(prompt, RawTest, contents=[prompt, img])
        return raw_output
    except Exception as e:
        return {"status": "error", "message": f"Image processing failed: {e}"}

def step_1_extract(input_text: str, image_file=None):
    if image_file:
        return extract_text_from_image(image_file)
    prompt = (
        "You are an OCR Text Extractor. The input text may have typos (e.g., 'Hgh', 'Hemglobin'). "
        "Extract the EXACT test names, values, units, and status (Low/High) into a list of strings, "
        "fixing only the most minor typos based on context. "
        "The confidence score must be hardcoded to 0.80. "
        "Input: " + input_text
    )
    return get_gemini_response(prompt, RawTest, contents=[prompt])

def step_2_normalize(raw_data: RawTest):
    raw_tests_str = "\n".join(raw_data.tests_raw)
    prompt = (
        "You are a Medical Data Normalizer. Standardize the following raw lab test results into JSON format. "
        f"Reference Ranges to USE : {STATIC_REF_RANGES}. "
        "Calculate the 'status' (low, normal, high) based on the value and these ranges. "
        f"Raw Test Data:\n{raw_tests_str}"
    )
    return get_gemini_response(prompt, NormalizedTestsOutput, contents=[prompt])

def step_3_summarize(normalized_data: NormalizedTestsOutput):
    tests_summary = "\n".join(
        [f"- {t.name}: {t.value} {t.unit} ({t.status})" for t in normalized_data.tests]
    )
    prompt = (
        "You are a Medical Explainer. Generate a patient-friendly summary and simple explanations for the "
        "following lab results. **CRITICAL SAFETY INSTRUCTION:** DO NOT provide a diagnosis or medical advice. "
        "Generate a summary under 15 words. "
        f"Lab Results:\n{tests_summary}"
    )
    return get_gemini_response(prompt, SummaryOutput, contents=[prompt])

@app.route('/simplify', methods=['POST'])
def simplify_report():
    input_text = request.form.get('text_input', '')
    image_file = request.files.get('image_input')
    if not input_text and not image_file:
        return jsonify({"status": "error", "message": "Must provide 'text_input' or 'image_input'."}), 400
    step1_result = step_1_extract(input_text, image_file)
    if step1_result.get("status") == "error":
         return jsonify({"status": "unprocessed", "reason": f"Step 1 Error: {step1_result.get('message')}"}), 500
    try:
        step1_validated = RawTest(**step1_result)
    except ValidationError:
        return jsonify({"status": "unprocessed", "reason": "Step 1: Failed to parse raw output to schema."}), 500
    step2_result = step_2_normalize(step1_validated)
    if step2_result.get("status") == "error":
        return jsonify({"status": "unprocessed", "reason": f"Step 2 Error: {step2_result.get('message')}"}), 500
    try:
        step2_validated = NormalizedTestsOutput(**step2_result)
    except ValidationError:
        return jsonify({"status": "unprocessed", "reason": "Step 2: Failed to normalize tests to schema."}), 500
    step3_result = step_3_summarize(step2_validated)
    if step3_result.get("status") == "error":
        return jsonify({"status": "unprocessed", "reason": f"Step 3 Error: {step3_result.get('message')}"}), 500
    final_output = FinalOutput(
        tests=step2_validated.tests,
        summary=step3_result.get('summary'),
        status="ok"
    )
    return jsonify(final_output.model_dump()), 200

if __name__ == '__main__':
    print("--- Service Starting (Run with 'python app.py') ---")
    app.run(debug=True, port=5000)