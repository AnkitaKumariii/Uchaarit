"""Temporary: why are some corrections broken? Run: python -m server.funny [how many lines]"""

import asyncio
import sys

from . import coach as coach_file
from .coach import Coach
from .config import Settings
from .main import load_client
from .samples import NO_MISTAKES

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
MORE = [
    ("What do you do on Sunday?", "I am washing my face and wearing my teeth."),
    ("How is your boss?", "My boss is very boring at me when I come late."),
    ("What did the doctor say?", "The doctor told me to eat the medicine three times and don't take tension."),
    ("How did you travel?", "I sat on the bus and the bus was full of crowd so I was hanging out."),
    ("What did you do at the wedding?", "We enjoyed a lot and ate the guests food."),
    ("Tell me about your house.", "My house is behind the front of the station."),
    ("What does your sister do?", "She is giving tuitions and her students are very naughty childs."),
    ("What is your hobby?", "My hobby is to cooking and I cook my family every Sunday."),
    ("Why did you leave your job?", "The salary was very short and the boss was eating my brain."),
    ("What did you say to your friend?", "I said him to open the light and close the fan."),
]


async def main():
    client, settings = load_client(), Settings()
    coach_file.note = lambda kind, text: print(f"      {text}")
    weak = ("Both of", "Stand in", "Pick up", "Will you", "The principal", "Why is the fan", "I talk, he", "I need one", "My headache", "I want to shave", "My wife", "I am very hardly", "I am catched", "These apricots", "My boss", "I said him", "I sat on")
    mine = [("What kind of day is it?", "Means it is good to start anything, it will be favorable. That's why.")]
    lines = [pair for pair in [*mine, *LINES, *MORE] if pair in mine or pair[1].startswith(weak)] * 2
    for wrong, pairs in ((True, lines), (False, FINE)):
        for question, answer in pairs:
            coach = Coach(client, settings, "everyday", opening=question)
            try:
                found = await coach.improve(question, answer)
                fix = found.fix
                shown = f"{fix.sentence} ({fix.said} -> {fix.better}, sentence: {bool(fix.aloud)}, big: {fix.big}, guess: {fix.guess})" if fix else None
                print(f"{'SAID' if wrong else 'FINE'}  {answer}\n  GOT {shown} | {found.doubt or '-'}", flush=True)
            except Exception as error:
                print(f"SAID  {answer}\n  ERROR {type(error).__name__} {str(error)[:100]}", flush=True)
            await asyncio.sleep(7)


asyncio.run(main())
