from flask import Blueprint, current_app, request, session
from pymysql.err import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from api_responses import error_response, success_response
from database import get_db_connection
from routes.auth_validation import (
    validate_login_payload,
    validate_registration_payload,
)
from routes.decorators import login_required
from services.reward_service import PROFILE_REGISTRATION_POINTS, award_points


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def hash_password(password):
    """Return a secure hash to store instead of the plain-text password."""
    return generate_password_hash(password)


def verify_password(password, password_hash):
    """Check a password against its stored hash."""
    return check_password_hash(password_hash, password)


def prepare_registration_record(payload):
    """Validate registration input and prepare a database-ready user record."""
    user_data, error_message = validate_registration_payload(payload)

    if error_message:
        return None, error_message

    password = user_data.pop("password")
    user_data["password_hash"] = hash_password(password)

    return user_data, None


def start_user_session(user_data):
    """Start a session using only public user fields."""
    session.clear()
    session["user_id"] = user_data["user_id"]
    session["full_name"] = user_data["full_name"]
    session["email"] = user_data["email"]
    session["role"] = user_data["role"]


@auth_bp.route("/register", methods=["POST"])
def register():
    payload = request.get_json(silent=True)
    user_data, error_message = prepare_registration_record(payload)

    if error_message:
        return error_response(message=error_message, status_code=400)

    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (
                    full_name,
                    email,
                    phone,
                    password_hash,
                    role,
                    address,
                    village,
                    district,
                    state,
                    preferred_language
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    user_data["full_name"],
                    user_data["email"],
                    user_data["phone"],
                    user_data["password_hash"],
                    user_data["role"],
                    user_data["address"],
                    user_data["village"],
                    user_data["district"],
                    user_data["state"],
                    user_data["preferred_language"],
                ),
            )
            user_id = cursor.lastrowid

        award_points(
            connection, user_id, PROFILE_REGISTRATION_POINTS,
            "Registration bonus", "registration", user_id
        )
        connection.commit()

        return success_response(
            data={
                "user_id": user_id,
                "full_name": user_data["full_name"],
                "email": user_data["email"],
                "role": user_data["role"],
            },
            message="Registration successful",
            status_code=201,
        )

    except IntegrityError:
        if connection is not None:
            connection.rollback()

        return error_response(
            message="Email or phone number is already registered",
            status_code=409,
        )

    except Exception:
        if connection is not None:
            connection.rollback()

        current_app.logger.exception("User registration failed")
        return error_response(
            message="Unable to register user",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    payload = request.get_json(silent=True)
    credentials, error_message = validate_login_payload(payload)

    if error_message:
        return error_response(message=error_message, status_code=400)

    connection = None

    try:
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, role
                FROM users
                WHERE email = %s
                """,
                (credentials["email"],),
            )
            user = cursor.fetchone()

        if user is None or not verify_password(
            credentials["password"],
            user["password_hash"],
        ):
            return error_response(
                message="Invalid email or password",
                status_code=401,
            )

        start_user_session(user)

        return success_response(
            data={
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "role": user["role"],
            },
            message="Login successful",
        )

    except Exception:
        current_app.logger.exception("User login failed")
        return error_response(
            message="Unable to log in",
            status_code=500,
        )

    finally:
        if connection is not None:
            connection.close()


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return success_response(message="Logged out successfully")


@auth_bp.route("/me", methods=["GET"])
@login_required
def current_user():
    user_data = {
        "user_id": session.get("user_id"),
        "full_name": session.get("full_name"),
        "email": session.get("email"),
        "role": session.get("role"),
    }

    return success_response(
        data=user_data,
        message="Current user retrieved successfully",
    )
