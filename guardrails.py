
import re

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine


# Initialize Presidio engines
analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()


# 1. Input validation
def input_guardrail(query: str):

    if not query or not query.strip():
        return False, "Question cannot be empty."

    if len(query) > 1000:
        return False, "Question is too long."

    return True, query


# 2. Employee authorization
def authorize_employee(requested_id, logged_in_id, role):

    role = role.lower()

    if role == "hr":
        return True

    if role == "employee":
        return requested_id == logged_in_id

    return False


# 3. Output PII protection
def output_guardrail(response: str, role: str):

    if not response:
        return "No response available."

    role = role.lower()

    if role not in ["employee", "hr"]:
        return "Response blocked: Invalid user role."

    # Detect PII in the response
    results = analyzer.analyze(
        text=response,
        entities=[
            "EMAIL_ADDRESS",
            "PHONE_NUMBER",
            "CREDIT_CARD"
        ],
        language="en"
    )

    # HR can view email and phone.
    # Credit card information remains masked for everyone.
    if role == "hr":

        results_to_mask = [
            item for item in results
            if item.entity_type == "CREDIT_CARD"
        ]

    # Employees must not see another person's PII.
    else:

        results_to_mask = results

    # Apply anonymization
    if results_to_mask:

        anonymized = anonymizer.anonymize(
            text=response,
            analyzer_results=results_to_mask
        )

        response = anonymized.text

    # Mask date of birth for employees only
    if role == "employee":

        response = re.sub(
            r"(?i)(date of birth\s*:\s*)(\d{4}-\d{2}-\d{2})",
            r"\1[DATE_OF_BIRTH]",
            response
        )

    return response
