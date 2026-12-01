
import sqlite3
import os


# Database file location
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "chat.db")


# 1. Connect to database
def get_connection():
    return sqlite3.connect(DB_PATH)


# 2. Create messages table
def create_chat_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            receiver_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# 3. Send a message
def send_message(sender_id, receiver_id, item_id, message):

    if not message or not message.strip():
        raise ValueError("Message cannot be empty.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO messages
        (sender_id, receiver_id, item_id, message)
        VALUES (?, ?, ?, ?)
    """, (sender_id, receiver_id, item_id, message.strip()))

    conn.commit()
    conn.close()

    return "Message sent successfully!"


# 4. Get conversation history
def get_messages(user1, user2, item_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT sender_id, message, created_at
        FROM messages
        WHERE (
            (sender_id = ? AND receiver_id = ?)
            OR
            (sender_id = ? AND receiver_id = ?)
        )
        AND item_id = ?
        ORDER BY created_at ASC
    """, (user1, user2, user2, user1, item_id))

    messages = cursor.fetchall()
    conn.close()

    return messages


# 5. Test the chat functionality
if __name__ == "__main__":

    try:
        create_chat_table()

        print("Welcome to Lost Item Matcher Chat!")

        message = input("Enter your message: ")

        print(send_message(
            1,
            2,
            101,
            message
        ))

        messages = get_messages(1, 2, 101)

        print("\nChat history:")

        for msg in messages:
            print(msg)

    except (ValueError, sqlite3.Error) as error:
        print("Error:", error)
