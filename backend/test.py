from engine import *
conversation = [
        {"role": "system", "content": "You are a helpful and friendly assistant."},
        {"role": "user", "content": "hello there"},
    ]

print("Sending request to API...")
answer = call_qwen_chat(
        messages=conversation,
        max_new_tokens=80,
        do_sample=False,
        repetition_penalty=1.08
    )

if answer:
    print("\nResponse from Qwen:")
    print(answer)
else:
    print("\nFailed to get a response from the API.")