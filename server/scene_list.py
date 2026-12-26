"""The words that are always the same kind in a situation: who is there, how it starts, and what is asked.

We wrote these ourselves. Nothing here is about a real company or a real person, and no topic is about religion,
politics or anything else that a stranger may not want to argue about.
"""

# --- Daily standup ----------------------------------------------------------

STANDUP_HELLOS = (
    "Good to see you all. Let's keep this short.",
    "Hi everyone. Quick standup, then back to work.",
    "Hello team. One round of updates, please.",
    "All right, everyone is here. Let's begin.",
    "Hi all. Let's hear where we are.",
    "Hello, everyone. Five minutes, no more.",
)
# The teammate goes first, so that the learner hears what a good update sounds like.
UPDATES = (
    "Yesterday I finished the search page. Today I'm testing it on phones. I'm still waiting for the new icons.",
    "I called twelve customers yesterday and wrote down what they said. Today I'll sort their answers. Nothing is in my way.",
    "Yesterday I checked last month's bills. Today I'll send the report. I need one missing receipt before I can finish.",
    "I wrote the first half of the training guide yesterday. Today I'll write the rest. I could use someone to read it.",
    "Yesterday I fixed the problem with the login page. Today I'm starting on the payment page. I'm not stuck on anything.",
    "I booked the hall for the event yesterday. Today I'll call the food people. I still don't know how many guests are coming.",
    "Yesterday I made the slides for Friday's meeting. Today I'll practise them. I'm waiting for the sales numbers.",
    "I packed half of the orders yesterday. Today I'll finish the rest. We are running out of boxes, so I need help with that.",
)
YOUR_TURN = (
    "Thanks, Rohan. Your turn. What did you finish, what's next, and what is in your way?",
    "Thank you, Rohan. Over to you. What have you done, what are you doing today, and are you stuck on anything?",
    "Good, thanks. And you? Tell us what you finished, what comes next, and what could slow you down.",
    "Thanks, Rohan. Now you. What did you do yesterday, what will you do today, and do you need anything from us?",
)
GOT_IT = ("Got it.", "Okay, thanks.", "Right, that helps.", "Good to know.", "Understood.")
HARD_QUESTIONS = (
    "We may need that a day earlier. What could you do?",
    "Say it isn't ready in time. Who would you tell, and what would you say?",
    "Which part of it worries you the most?",
    "How will we know that it is really finished?",
    "What could someone else on the team do for you?",
    "If you could finish only one thing today, which would it be, and why?",
    "What will you do if it takes longer than you think?",
    "What did you learn from it that the rest of us should know?",
)
STANDUP_OVER = "Thanks, everyone. That's all for today."

# --- Group discussion --------------------------------------------------------

DISCUSSION_HELLOS = (
    "Welcome to the group discussion.",
    "Hello, everyone. Let's begin our group discussion.",
    "Good to have all three of you here.",
    "Hello and welcome. This is a group discussion, so please listen to each other too.",
)
RULES = "You can agree or disagree. Think for a few seconds. Then anyone can start."
INVITES = (
    "Let's hear from you now. What do you think?",
    "We haven't heard your side yet. Where do you stand?",
    "Let me stop you two there. What is your view?",
    "I'd like to bring you in. Which of them do you agree with, and why?",
)
SUM_UP = "We are almost out of time. Please sum up what the group said, and tell us where you stand."
DISCUSSION_OVER = "Thank you, everyone. That's the end of our discussion."

DISCUSSION_TOPICS = (
    "College attendance should be a student's own choice.",
    "Everyone should work for a year before going to college.",
    "Working from home is better than working in an office.",
    "Marks say very little about how good someone will be at a job.",
    "Phones should be kept out of classrooms.",
    "It is better to start a small business than to take a job.",
    "Every student should learn to cook before leaving school.",
    "Group projects teach more than exams do.",
    "Social media does students more harm than good.",
    "A job you love is worth a lower salary.",
    "Online classes can take the place of classroom teaching.",
    "Offices should close for one more day every week.",
    "Every student should have a part-time job.",
    "Big cities are the best place to start a career.",
    "Exams should let students use their books.",
    "People should change jobs every few years.",
    "Learning from mistakes is better than learning from advice.",
    "Artificial intelligence will help beginners more than it hurts them.",
    "Students should give marks to their teachers.",
    "Cities should have fewer cars and more buses.",
    "Reading books is better than watching videos to learn something.",
    "Being on time matters more than being talented.",
    "Sports should count as much as studies in school.",
    "Shopping online is better than going to a shop.",
    "A leader should be liked by the team.",
    "It is better to know a little about many things than a lot about one.",
    "Homework should have no place in schools.",
    "Meetings at work are mostly a waste of time.",
    "Friends should not work in the same team.",
    "Everyone should learn how to manage money in school.",
    "Competition brings out the best in people.",
    "Internships should always be paid.",
    "Plastic bags should not be sold at all.",
    "Living away from home is the best teacher.",
    "Companies should hire for attitude and teach the skills.",
    "Paper books will disappear one day.",
    "Young people have too many choices today.",
    "Hard work matters more than luck.",
    "College should last only two years.",
    "Everyone should do some work for their neighbourhood.",
)

# --- Explaining a project ----------------------------------------------------

NEWCOMER_HELLOS = (
    "Hi, I'm Ishita. I work in a very different field, so explain it as you would to a neighbour. What is your project?",
    "Hello, I'm Ishita. I know nothing about your subject, but I'm curious. What did you make or do?",
    "Hi there, I'm Ishita. Imagine we just met on a train. What is this project of yours about?",
    "Hello, Ishita here. Please use easy words with me. What is your project?",
)
EXPERT_HELLOS = (
    "Hello, I'm Dev. I've worked in your field for years, so you can go into detail. What is your project?",
    "Hi, Dev here. I've seen many projects like this, so tell me what makes yours different. What did you work on?",
    "Hello, I'm Dev. I'd like to know how you think. Which project will you tell me about?",
    "Hi, I'm Dev. Walk me through your project, and I'll ask as we go. What is it?",
)
MANAGER_HELLOS = (
    "Hi, I'm Neha. I have a meeting soon, so start with the main thing. What is your project?",
    "Hello, Neha here. I have only a few minutes. What is your project, and why should I care?",
    "Hi, I'm Neha. I need to explain your project to my own boss later. What is it?",
    "Hello, I'm Neha. Give me the short version first. What did you work on?",
)
UNDERSTOOD = "Let me check that I understood."
WHAT_IS_WRONG = "What did I get wrong, or leave out?"
THIRTY_SECONDS = "Last thing. We have thirty seconds. Tell me the whole project again, from the start, in three or four sentences."
PROJECT_OVER = "Thank you. Now I can tell someone else about your project."
