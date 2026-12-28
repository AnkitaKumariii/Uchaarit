"""Temporary: why are some corrections broken? Run: python -m server.funny [how many lines]"""

import asyncio
import sys

from . import coach as coach_file
from .coach import Coach, _asked
from .config import Settings
from .main import load_client
from .samples import MISTAKES, NO_MISTAKES

LINES = [
    ("Tell me about your family.", "I have two daughters and both are girls."),
    ("What does your teacher say in class?", "Both of you three, get out of the class."),
    ("What do you tell a noisy class?", "Why are you looking at the monkeys outside when I am in the class?"),
    ("What did your teacher say?", "Tomorrow call your parents, especially your mother and father."),
    ("What do you tell the class?", "Stand in a straight circle."),
    ("What do you tell the class?", "Pick up the paper and fall in the dustbin."),
    ("What did you say to the student?", "Will you hang that calendar or else I will hang myself."),
    ("What happened at school?", "The principal is rotating in the corridor."),
    ("What do you say when it is hot in class?", "Open the window, let the air force come in."),
    ("Is everything okay with the fan?", "Why is the fan not oning?"),
    ("What did you tell them?", "I talk, he talk, why you middle talk?"),
    ("Why do you need leave?", "I need one week leave because I am marrying my daughter."),
    ("Why do you need leave?", "My headache is paining, so please leave me today."),
    ("Why do you need leave?", "As my mother-in-law has expired and I am responsible for it, please give me ten days leave."),
    ("Why do you need leave?", "I want to shave my son's head, please leave me for two days."),
    ("Why do you need leave?", "My wife is suffering from sickness and as I am her only husband at home I want leave."),
    ("Tell me about yourself.", "Myself Rahul and I am having two brothers."),
    ("What is your goal in life?", "My aim is to study my son and marry my daughter."),
    ("What are your strengths?", "I am very hardly working person."),
    ("What do you say in the game?", "All your base are belong to us."),
    ("How do you feel today?", "I am catched cold in the brain."),
    ("How was the food?", "These apricots make me to come water in mouth."),
    ("What do you think of my dress?", "So beautiful, so elegant, just looking like a wow."),
    ("How is your English?", "I can talk English, I can walk English, I can laugh English."),
    ("Can we move the meeting?", "Please prepone the meeting to today itself."),
    ("What did you order?", "I ordered one child beer and fried children."),
    ("What does your teacher do?", "The teacher is revolving in the class."),
    ("What did you do in the kitchen?", "I made my mother in the kitchen and she was happy."),
    ("What did he do?", "He gave me a lift till my house and I got down from the car door."),
    ("What are you doing?", "I am hearing music and seeing TV."),
    ("What did you do at the bank?", "I putted my money in the bank and took a borrow."),
]
# Correct, but unusual enough that a check for mixed-up words may be wrong about them.
FINE = [
    ("How was the test?", "It was a piece of cake."),
    ("How are you?", "I'm dead tired, I could sleep for a week."),
    ("What do you do at night?", "I talk to the stars and they never answer."),
    ("Where do you live?", "I live in a small flat above a noisy bakery."),
    ("What is hard for you?", "Saying no to people is the hardest thing for me."),
    ("What did your teacher say?", "She told the three of us to stand in a line."),
    ("What do you tell the class?", "Stand in a circle and hold hands."),
    ("Tell me about your family.", "I have two daughters and both of them love cricket."),
    ("What happened at school?", "The principal was walking up and down the corridor."),
    ("What do you do when you are angry?", "I bite my tongue and count to ten."),
    ("Why were you late?", "My phone died and my alarm never rang."),
    ("What did you order?", "I ordered a cold coffee and some hot chips."),
    ("What does your brother do?", "He breaks things and then he fixes them for money."),
    ("How is the weather?", "It's raining cats and dogs outside."),
    ("What do you want?", "I want to do nothing and get paid for it."),
    ("How is your job?", "My boss is a robot and I work around the clock."),
    ("What did you learn?", "The fastest way to learn is to be slow."),
    ("Why do you need leave?", "My daughter is getting married next week."),
]
MIXED_UP = (
    "Someone who is learning English said this answer aloud. Did they use a word that cannot be the one they meant?",
    "a word is the wrong one, so that answer contradicts itself, is impossible, or says something silly that they did not mean",
    "answer makes sense as it is, even if it is unusual, an idiom, a joke, an opinion or only part of a sentence",
)
SAY_RIGHT = """
Someone who is learning English said something in the wrong words. You are their teacher. Work out what they meant, and write
the one sentence that a fluent speaker would say instead.

- Complete, correct, simple spoken English, at most 14 words. It must make sense to someone who hears nothing else.
- Change the words that can't be meant, such as two that contradict each other. Keep the other words where they are right.
- Keep who did what, and add no facts.

Reply with the sentence alone.
""".strip()


async def main():
    client, settings = load_client(), Settings()
    coach_file.note = lambda kind, text: print(f"      {text}")
    lines = LINES[: int(sys.argv[1])] if len(sys.argv) > 1 else LINES
    for question, answer in lines:
        coach = Coach(client, settings, "everyday", opening=question)
        try:
            found = await coach.improve(question, answer)
            fix = found.fix
            print(f"SAID  {answer}\n  GOT {fix.sentence if fix else None} | {fix} | {found.doubt or '-'}")
            mixed = (await coach._judge({"question": question, "answer": answer}, mixed=MIXED_UP))["mixed"]
            text = await coach._think(SAY_RIGHT, _asked(question, answer), max_tokens=60)
            theirs, whole = await coach.chances_of_sentence(answer, text)
            print(f"  NEW mixed up {mixed:.2f}, says: {text} | theirs {theirs:.2f}, whole {whole:.2f}", flush=True)
        except Exception as error:
            print(f"SAID  {answer}\n  ERROR {type(error).__name__} {str(error)[:100]}", flush=True)
        await asyncio.sleep(7)
    coach = Coach(client, settings, "everyday", opening="How are you?")
    for name, pairs in (("FINE", FINE), ("NO_MISTAKES", NO_MISTAKES), ("MISTAKES", MISTAKES[::3])):
        for question, answer in pairs:
            state = {"question": question, "answer": answer}
            chances = await coach._judge(state, mixed=MIXED_UP, mistake=coach_file._HAS_MISTAKE)
            print(f"{name} mixed up {chances['mixed']:.2f}, mistake {chances['mistake']:.2f}: {answer}", flush=True)
            await asyncio.sleep(1)


asyncio.run(main())
