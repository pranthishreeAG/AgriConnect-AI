from flask import jsonify


def success_response(
    data=None,
    message="Operation completed successfully",
    status_code=200,
):
    return (
        jsonify(
            {
                "success": True,
                "message": message,
                "data": {} if data is None else data,
            }
        ),
        status_code,
    )


def error_response(message="An error occurred", status_code=400):
    return (
        jsonify(
            {
                "success": False,
                "message": message,
                "data": None,
            }
        ),
        status_code,
    )