import re


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_registration_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    full_name = payload.get("full_name")
    email = payload.get("email")
    password = payload.get("password")
    role = payload.get("role")

    if not isinstance(full_name, str) or not full_name.strip():
        return None, "full_name is required"

    if len(full_name.strip()) > 100:
        return None, "full_name must be 100 characters or fewer"

    if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
        return None, "A valid email is required"

    email = email.strip().lower()
    if len(email) > 150:
        return None, "email must be 150 characters or fewer"

    if not isinstance(password, str) or not password:
        return None, "password is required"

    if not isinstance(role, str) or role.strip().lower() not in {"farmer", "buyer"}:
        return None, "role must be farmer or buyer"

    optional_limits = {
        "phone": 20,
        "address": 255,
        "village": 100,
        "district": 100,
        "state": 100,
        "preferred_language": 30,
    }

    cleaned = {
        "full_name": full_name.strip(),
        "email": email,
        "password": password,
        "role": role.strip().lower(),
    }

    for field, max_length in optional_limits.items():
        value = payload.get(field)

        if value is None or value == "":
            cleaned[field] = None
            continue

        if not isinstance(value, str):
            return None, f"{field} must be text"

        value = value.strip()
        if len(value) > max_length:
            return None, f"{field} must be {max_length} characters or fewer"

        cleaned[field] = value or None

    return cleaned, None


def validate_login_payload(payload):
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object"

    email = payload.get("email")
    password = payload.get("password")

    if not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip()):
        return None, "A valid email is required"

    if not isinstance(password, str) or not password:
        return None, "password is required"

    return {
        "email": email.strip().lower(),
        "password": password,
    }, None