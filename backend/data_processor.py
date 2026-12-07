import json
from pathlib import Path


# ==========================================
# RUNE AI - Data Processing System
# ==========================================

BASE_DIR = Path(__file__).parent

DATA_FILE = BASE_DIR / "data" / "text" / "conversations.jsonl"

PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_FILE = PROCESSED_DIR / "cleaned_conversations.jsonl"


# ==========================================
# Load Dataset
# ==========================================

def load_dataset(file_path):
    conversations = []

    if not file_path.exists():
        print(f"File not found: {file_path}")
        return conversations

    with open(file_path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                conversation = json.loads(line)
                conversations.append(conversation)

            except json.JSONDecodeError:
                print(f"Invalid JSON at line {line_number}")

    return conversations


# ==========================================
# Clean Text
# ==========================================

def clean_text(text):
    if not isinstance(text, str):
        return ""

    return " ".join(text.split())


# ==========================================
# Validate Conversation
# ==========================================

def validate_conversation(conversation):

    if not isinstance(conversation, dict):
        return False

    required_fields = ["id", "task", "language", "messages"]

    for field in required_fields:
        if field not in conversation:
            return False

        if not isinstance(conversation[field], str) and field != "messages":
            return False

        if field != "messages" and not conversation[field].strip():
            return False

    messages = conversation["messages"]

    if not isinstance(messages, list) or not messages:
        return False

    for message in messages:

        if not isinstance(message, dict):
            return False

        if "role" not in message or "content" not in message:
            return False

        if not isinstance(message["role"], str):
            return False

        if not isinstance(message["content"], str):
            return False

        if not message["role"].strip():
            return False

        if not message["content"].strip():
            return False

    return True


# ==========================================
# Clean Conversation
# ==========================================

def clean_conversation(conversation):

    cleaned = conversation.copy()

    cleaned["id"] = clean_text(cleaned["id"])
    cleaned["task"] = clean_text(cleaned["task"])
    cleaned["language"] = clean_text(cleaned["language"])

    cleaned_messages = []

    for message in cleaned["messages"]:

        cleaned_message = message.copy()

        cleaned_message["role"] = clean_text(
            cleaned_message["role"]
        )

        cleaned_message["content"] = clean_text(
            cleaned_message["content"]
        )

        cleaned_messages.append(cleaned_message)

    cleaned["messages"] = cleaned_messages

    return cleaned


# ==========================================
# Remove Duplicate Conversations
# ==========================================

def remove_duplicates(conversations):

    unique_conversations = []
    seen_ids = set()

    for conversation in conversations:

        conversation_id = conversation["id"]

        if conversation_id not in seen_ids:

            unique_conversations.append(conversation)
            seen_ids.add(conversation_id)

    removed_count = len(conversations) - len(unique_conversations)

    return unique_conversations, removed_count


# ==========================================
# Process Dataset
# ==========================================

def process_dataset():

    print("RUNE AI Data Processing Started")

    conversations = load_dataset(DATA_FILE)

    print(f"Loaded conversations: {len(conversations)}")

    valid_conversations = []

    for conversation in conversations:

        if validate_conversation(conversation):

            cleaned = clean_conversation(conversation)

            if validate_conversation(cleaned):
                valid_conversations.append(cleaned)

        else:
            print("Invalid conversation skipped.")

    print(f"Valid conversations: {len(valid_conversations)}")

    unique_conversations, removed_count = remove_duplicates(
        valid_conversations
    )

    print(f"Duplicates removed: {removed_count}")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with open(PROCESSED_FILE, "w", encoding="utf-8") as file:

        for conversation in unique_conversations:

            file.write(
                json.dumps(conversation, ensure_ascii=False) + "\n"
            )

    print(f"Processed conversations: {len(unique_conversations)}")
    print(f"Saved to: {PROCESSED_FILE}")

    print("RUNE AI Data Processing Completed")


# ==========================================
# Main
# ==========================================

if __name__ == "__main__":
    process_dataset()