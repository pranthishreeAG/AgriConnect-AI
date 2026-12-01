
from flask import Blueprint, session
from database import get_db_connection
from routes.decorators import login_required
from api_responses import success_response, error_response

notifications_bp = Blueprint("notifications", __name__)


# GET MY NOTIFICATIONS
@notifications_bp.route("/api/notifications", methods=["GET"])
@login_required
def get_my_notifications():

    user_id = session.get("user_id")

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    notification_id,
                    title,
                    message,
                    notification_type,
                    is_read,
                    created_at
                FROM notifications
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,)
            )

            notifications = cur.fetchall()

        return success_response(
            data={"notifications": notifications},
            message="Notifications retrieved successfully"
        )

    except Exception:
        return error_response("Failed to retrieve notifications", 500)

    finally:
        conn.close()


# MARK NOTIFICATION AS READ
@notifications_bp.route(
    "/api/notifications/<int:notification_id>/read",
    methods=["PUT"]
)
@login_required
def mark_notification_read(notification_id):

    user_id = session.get("user_id")

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE notifications
                SET is_read = 1
                WHERE notification_id = %s
                AND user_id = %s
                """,
                (notification_id, user_id)
            )

            updated = cur.rowcount
            conn.commit()

        if updated == 0:
            return error_response(
                "Notification not found",
                404
            )

        return success_response(
            message="Notification marked as read"
        )

    except Exception:
        conn.rollback()
        return error_response("Failed to update notification", 500)

    finally:
        conn.close()


# GET UNREAD NOTIFICATION COUNT
@notifications_bp.route(
    "/api/notifications/unread-count",
    methods=["GET"]
)
@login_required
def get_unread_notification_count():

    user_id = session.get("user_id")

    conn = get_db_connection()

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT COUNT(*) AS unread_count
                FROM notifications
                WHERE user_id = %s AND is_read = 0
                """,
                (user_id,)
            )

            result = cur.fetchone()

        return success_response(
            data={"unread_count": result["unread_count"]},
            message="Unread notification count retrieved"
        )

    except Exception:
        return error_response(
            "Failed to retrieve unread count",
            500
        )

    finally:
        conn.close()
