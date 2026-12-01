
from functools import wraps

from flask import session, redirect, url_for, request

from api_responses import error_response


def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not session.get("user_id"):
            return error_response(
                message="Authentication required",
                status_code=401,
            )

        return view_function(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped_view(*args, **kwargs):
            if not session.get("user_id"):
                return error_response(
                    message="Authentication required",
                    status_code=401,
                )

            if session.get("role") not in allowed_roles:
                return error_response(
                    message="Permission denied",
                    status_code=403,
                )

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator


def page_role_required(*allowed_roles):
    def decorator(view_function):
        @wraps(view_function)
        def wrapped_view(*args, **kwargs):
            if not session.get("user_id"):
                return redirect("/login")

            if session.get("role") not in allowed_roles:
                return redirect("/")

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator
