from dataMod import LlamaCppClient

client = LlamaCppClient()

# one-shot
# print(client.complete([{"role": "user", "content": ""}]))

# streaming print
for chunk in client.stream([{"role": "user", "content": ""}]):
    print(chunk, end="", flush=True)

# conversational style
history = []
while True:
    user_msg = input("\nYou: ")
    if user_msg.lower() in ["exit", "quit"]:
        break
    reply, history = client.chat(user_msg, history)
    print("Qwen:", reply)