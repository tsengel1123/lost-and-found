
import sqlite3
import os


# Database file location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "chat.db")


# 1. Connect to database
def get_connection():
    return sqlite3.connect(DB_PATH)


# 2. Create notifications table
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


# 3. Create a new notification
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


# 4. Get all notifications for a user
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


# 5. Count unread notifications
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


# 6. Mark notification as read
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


# 7. Test notification functionality
if __name__ == "__main__":

    try:
        create_notification_table()

        print("Welcome to Lost Item Matcher Notifications!")

        print(create_notification(
            1,
            "A possible match was found!"
        ))

        notifications = get_notifications(1)

        print("\nMy notifications:")

        for notification in notifications:
            print(notification)

        print("\nUnread notifications:")
        print(count_unread_notifications(1))

        if notifications:
            notification_id = notifications[0][0]
            print("\n" + mark_as_read(notification_id))

        print("\nUnread notifications after reading:")
        print(count_unread_notifications(1))

    except (ValueError, sqlite3.Error) as error:
        print("Error:", error)
