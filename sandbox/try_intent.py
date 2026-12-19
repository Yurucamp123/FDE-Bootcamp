from intent import classify

# MESSAGE = {
#     "Hi, where is my-order DS-20417? It was due on Monday. I need it now, please.",
#     "I want to return the laptop from order DS-20328. It is too loud",
#     "Third time I am writing. I want a real person, now!",
# }

MESSAGE = {
    "Hi, Where is my order DS-29234? It was due on Friday but I have not received any information about it yet.",
    "Hey, I want to return a laptop? It is too loud and I want a refund.",
    "I want to return a smartphone because it is not working. I need a person right now and I need a refund. Now!"
}

for message in MESSAGE:
    result = classify(message)
    print(result["intent"], result["order_number"], result["needs_human"])