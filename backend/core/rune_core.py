# ==========================================
# RUNE CORE
# Core Processing Engine - Version 0.1
# ==========================================

class RuneCore:

    def __init__(self):
        self.name = "RUNE CORE"
        self.version = "0.1"

    def validate_input(self, question):
        if not isinstance(question, str):
            return False

        if not question.strip():
            return False

        return True

    def detect_language(self, question):
        for character in question:
            if '\u0600' <= character <= '\u06FF':
                return "ar"

        return "en"

    def process(self, question):

        if not self.validate_input(question):
            return {
                "success": False,
                "language": None,
                "message": "Please enter a valid question."
            }

        question = question.strip()
        language = self.detect_language(question)

        return {
            "success": True,
            "language": language,
            "question": question,
            "message": "Question processed successfully."
        }


if __name__ == "__main__":

    core = RuneCore()

    print("=" * 40)
    print(core.name)
    print("Version:", core.version)
    print("=" * 40)

    test_question = input("Enter a test question: ")

    result = core.process(test_question)

    print("\nProcessing Result:")
    for key, value in result.items():
        print(f"{key}: {value}")