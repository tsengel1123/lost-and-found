import sqlite3

# Connect to database
def get_connection():
    return sqlite3.connect("chat.db")

# Create notifications table
def create_notification_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

# Create a new notification
def create_notification(user_id, message):

    if not message or not message.strip():
        raise ValueError("Notification message cannot be empty.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO notifications (user_id, message)
        VALUES (?, ?)
    """, (user_id, message.strip()))

    conn.commit()
    conn.close()

    return "Notification created successfully!"

# Get all notifications for a user
def get_notifications(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT notification_id, message, is_read, created_at
        FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC
    """, (user_id,))

    notifications = cursor.fetchall()
    conn.close()

    return notifications

# Count unread notifications
def count_unread_notifications(user_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM notifications
        WHERE user_id = ? AND is_read = 0
    """, (user_id,))

    count = cursor.fetchone()[0]
    conn.close()

    return count

# Mark notification as read
def mark_as_read(notification_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE notifications
        SET is_read = 1
        WHERE notification_id = ?
    """, (notification_id,))

    conn.commit()
    conn.close()

    return "Notification marked as read!"
