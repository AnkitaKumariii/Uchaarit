"""Sentences for testing the one fix. Each has the words a good fix would contain.

None means the sentence is fine and must be left alone.
"""

SEEN = [  # Used while writing the coach's instructions.
    ("um yesterday I have went to uh my college then I was meeting my friends", r"I went|I met"),
    ("my brother don't like to eat outside food so we was cooking at home", r"doesn't like|we were"),
    ("last week I travelled to Mumbai for give one exam and it go very well", r"Mumbai to|it went"),
    ("my father is having his own shop near the station", r"father has"),
    ("she have completed her project and she is knowing Python", r"she has|she knows"),
    ("I didn't went to the party because I was feeling sick", r"didn't go"),
    ("I went to the market with my mother and we bought some mangoes", None),
    ("I am doing my graduation in Pune and my cousin brother stays with me", None),
    ("I passed out in 2025 and since then I have been preparing for interviews", None),
    ("um I I like cricket because it it teaches you patience", None),
]

NEW = [  # Kept apart from the instructions, to show how it does on unfamiliar English.
    ("he is working here since five years", r"has been working|for five years"),
    ("one of my friend told me about this job", r"my friends"),
    ("I am agree with your point", r"I agree"),
    ("there is many students in my class", r"there are"),
    ("if I will get this job I will move to Bangalore", r"\bI get\b"),
    ("she told me that she can't able to come", r"can't come|couldn't come|(isn't|wasn't|not) able"),
    ("my father works in a bank and my mother is a teacher", None),
    ("I have been learning guitar for two years and I really enjoy it", None),
    ("yesterday I woke up late so I missed the bus", None),
    ("my hometown is Indore and it is famous for poha", None),
]
