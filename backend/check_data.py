import json
from pathlib import Path

data_file = Path(__file__).parent / "data" / "text" / "conversations.jsonl"

with open(data_file, "r", encoding="utf-8") as file:
    for line_number, line in enumerate(file, start=1):
        try:
            data = json.loads(line)

            assert "id" in data
            assert "task" in data
            assert "language" in data
            assert "messages" in data

            print(f"Line {line_number}: Valid")

        except (json.JSONDecodeError, AssertionError) as error:
            print(f"Line {line_number}: Error - {error}")

print("Data check finished.")