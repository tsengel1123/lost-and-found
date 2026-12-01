import sqlite3

# Connect to database
def get_connection():
    return sqlite3.connect("chat.db")

# Create messages table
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
  
# Send a message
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

# Get conversation history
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
