import os
import re
from datetime import date, datetime
from django.core.exceptions import ValidationError
from django.core.validators import validate_email as django_validate_email


ALLOWED_RESUME_EXTENSIONS = {'.pdf', '.doc', '.docx', '.txt'}
ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
MAX_UPLOAD_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def validate_name(value, field_label="Full Name"):
    val = (value or "").strip()
    if len(val) < 2 or len(val) > 100:
        return f"{field_label} must be between 2 and 100 characters."
    if not re.match(r"^[A-Za-z\s.\-']+$", val):
        return f"{field_label} should contain only letters and spaces (no numbers or special characters)."
    return None


def validate_phone(value):
    val = (value or "").strip()
    if not val.isdigit() or len(val) != 10:
        return "Phone number must be a valid 10-digit numeric value."
    return None


def validate_email_address(value):
    val = (value or "").strip()
    try:
        django_validate_email(val)
    except ValidationError:
        return "Please enter a valid email address."
    return None


def validate_experience_field(value, required=True):
    val = (value or "").strip()
    if not val:
        return "Experience is required." if required else None

    lower = val.lower()
    if "fresher" in lower or "entry" in lower:
        return None

    # Reject negative numbers like "-2 years"
    if re.search(r"(?:^|\s)-\d+", val):
        return "Experience cannot be a negative number."

    nums = re.findall(r"\d+(?:\.\d+)?", val)
    if not nums:
        return "Experience must include a valid number of years (e.g., '2 years', '1-3 years') or 'Fresher'."

    parsed = [float(n) for n in nums]
    if any(n > 50 for n in parsed):
        return "Experience years must be 50 or less."
    if len(parsed) >= 2 and parsed[0] > parsed[1]:
        return "Experience range is invalid (minimum years cannot exceed maximum years)."
    return None


def validate_deadline_date(value):
    val = (value or "").strip()
    if not val:
        return None, "Application deadline is required."
    try:
        parsed_date = datetime.strptime(val, "%Y-%m-%d").date()
    except ValueError:
        return None, "Application deadline must be a valid date (YYYY-MM-DD)."

    if parsed_date < date.today():
        return None, "Application deadline cannot be in the past."
    return parsed_date, None


def validate_job_fields(data, valid_job_types):
    """Validate all Job posting/editing fields. Returns list of error strings."""
    errors = []
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    skills = (data.get("skills") or "").strip()
    qualification = (data.get("qualification") or "").strip()
    experience = (data.get("experience") or "").strip()
    location = (data.get("location") or "").strip()
    job_type = (data.get("job_type") or "").strip()
    deadline_str = (data.get("application_deadline") or "").strip()

    if len(title) < 3 or title.isdigit():
        errors.append("Job title must be at least 3 characters and cannot be purely numeric.")
    if len(description) < 10:
        errors.append("Job description must be at least 10 characters.")
    if not skills or skills.replace(",", "").strip().isdigit():
        errors.append("Required skills must contain valid skill names.")
    if len(qualification) < 2 or qualification.isdigit():
        errors.append("Qualification must be at least 2 characters and cannot be purely numeric.")

    exp_err = validate_experience_field(experience, required=True)
    if exp_err:
        errors.append(exp_err)

    if len(location) < 2 or location.isdigit():
        errors.append("Location must be at least 2 characters and cannot be purely numeric.")
    if job_type not in valid_job_types:
        errors.append("Please select a valid job type.")

    _, date_err = validate_deadline_date(deadline_str)
    if date_err:
        errors.append(date_err)

    return errors


def validate_uploaded_file(file_obj, allowed_extensions, label="File"):
    if not file_obj:
        return None
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in allowed_extensions:
        return f"{label} must be one of: {', '.join(sorted(allowed_extensions))}."
    if file_obj.size > MAX_UPLOAD_SIZE_BYTES:
        return f"{label} size must not exceed 5 MB."
    return None
