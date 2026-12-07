import json
import shutil
from pathlib import Path

# File paths
DATA_FILE = Path(__file__).parent / "data" / "text" / "conversations.jsonl"
BACKUP_FILE = DATA_FILE.with_name("conversations_backup.jsonl")


# Load dataset
def load_dataset():
    conversations = []

    with open(DATA_FILE, "r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                conversations.append(json.loads(line))

    return conversations


# Create backup
def create_backup():
    if not BACKUP_FILE.exists():
        shutil.copy2(DATA_FILE, BACKUP_FILE)
        print("Backup created successfully!")
    else:
        print("Backup already exists!")


# Filter by language
def filter_by_language(language):
    conversations = load_dataset()

    return [
        conversation
        for conversation in conversations
        if conversation["language"] == language
    ]


# Filter by task
def filter_by_task(task):
    conversations = load_dataset()

    return [
        conversation
        for conversation in conversations
        if conversation["task"] == task
    ]


# Find conversation by ID
def find_conversation(conversation_id):
    conversations = load_dataset()

    for conversation in conversations:
        if conversation["id"] == conversation_id:
            return conversation

    return None


# Validate conversation
def validate_conversation(conversation):
    required_fields = ["id", "task", "language", "messages"]

    for field in required_fields:
        if field not in conversation:
            return False

    if not isinstance(conversation["messages"], list):
        return False

    if len(conversation["messages"]) == 0:
        return False

    for message in conversation["messages"]:
        if not isinstance(message, dict):
            return False

        if "role" not in message or "content" not in message:
            return False

    return True


# Add conversation
def add_conversation(conversation):
    if not validate_conversation(conversation):
        print("Invalid conversation! Cannot add it.")
        return

    conversations = load_dataset()

    for item in conversations:
        if item["id"] == conversation["id"]:
            print("Conversation already exists!")
            return

    with open(DATA_FILE, "a", encoding="utf-8") as file:
        file.write(
            json.dumps(conversation, ensure_ascii=False) + "\n"
        )

    print("Conversation added successfully!")


# Remove duplicate conversations
def remove_duplicates():
    conversations = load_dataset()

    unique_conversations = []
    seen_ids = set()

    for conversation in conversations:
        conversation_id = conversation["id"]

        if conversation_id not in seen_ids:
            unique_conversations.append(conversation)
            seen_ids.add(conversation_id)

    with open(DATA_FILE, "w", encoding="utf-8") as file:
        for conversation in unique_conversations:
            file.write(
                json.dumps(conversation, ensure_ascii=False) + "\n"
            )

    removed = len(conversations) - len(unique_conversations)

    print(f"Duplicates removed: {removed}")
    print(f"Remaining conversations: {len(unique_conversations)}")


# Main program
if __name__ == "__main__":

    create_backup()

    remove_duplicates()

    dataset = load_dataset()

    print(f"Final conversations: {len(dataset)}")

    for conversation in dataset:
        print("ID:", conversation["id"])