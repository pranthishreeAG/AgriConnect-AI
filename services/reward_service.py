PROFILE_REGISTRATION_POINTS = 5
SUCCESSFUL_TRANSACTION_POINTS = 10


def available_points(cursor, user_id):
    cursor.execute(
        """
        SELECT
            COALESCE(
                SUM(CASE WHEN entry_type = 'earned' THEN points ELSE 0 END),
                0
            ) AS earned_points,
            COALESCE(
                SUM(CASE WHEN entry_type = 'redeemed' THEN points ELSE 0 END),
                0
            ) AS redeemed_points
        FROM rewards
        WHERE user_id = %s
        """,
        (user_id,),
    )
    totals = cursor.fetchone()
    return int(totals["earned_points"] or 0) - int(totals["redeemed_points"] or 0)


def award_points(connection, user_id, points, reason, reference_type, reference_id):
    """Award points once for a backend-controlled activity inside caller transaction."""
    if not (user_id and points > 0 and reference_type and reference_id):
        return False

    with connection.cursor() as cursor:
        # This user-row lock serializes reward writes even though the agreed schema
        # does not have a unique constraint for reward references.
        cursor.execute(
            "SELECT user_id FROM users WHERE user_id = %s FOR UPDATE",
            (user_id,),
        )
        if cursor.fetchone() is None:
            return False

        cursor.execute(
            """SELECT reward_id FROM rewards
               WHERE user_id = %s AND entry_type = 'earned'
                 AND reference_type = %s AND reference_id = %s
               LIMIT 1""",
            (user_id, reference_type, reference_id),
        )
        if cursor.fetchone() is not None:
            return False

        cursor.execute(
            """INSERT INTO rewards
               (user_id, points, entry_type, reason, reference_type, reference_id)
               VALUES (%s, %s, 'earned', %s, %s, %s)""",
            (user_id, points, reason, reference_type, reference_id),
        )
    return True


def record_redemption(cursor, user_id, points, equipment_order_id, equipment_name):
    cursor.execute(
        """INSERT INTO rewards
           (user_id, points, entry_type, reason, reference_type, reference_id)
           VALUES (%s, %s, 'redeemed', %s, 'equipment_order', %s)""",
        (
            user_id,
            points,
            f"Redeemed points for {equipment_name}",
            equipment_order_id,
        ),
    )
