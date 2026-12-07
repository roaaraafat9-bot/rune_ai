from knowledge_base import KnowledgeBase

print("Starting RUNE Context Test...")

kb = KnowledgeBase()

question = "ما الفرق بين الذكاء الاصطناعي والتعلم الآلي والتعلم العميق؟"

context = kb.get_context(question, top_k=3)

print("\n" + "=" * 50)
print("QUESTION")
print("=" * 50)
print(question)

print("\n" + "=" * 50)
print("RETRIEVED CONTEXT")
print("=" * 50)
print(context)

print("\n" + "=" * 50)
print("CONTEXT TEST COMPLETED!")
print("=" * 50)