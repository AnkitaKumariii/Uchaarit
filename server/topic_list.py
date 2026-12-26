"""The topics for the 45-second challenge, with points to make and words to use.

We wrote these ourselves, and kept the points to what is widely agreed, because learners will repeat them in interviews.
The areas are the jobs in interview.py, and "general". For each area there are three levels.
Each word comes with its meaning, after the colon.
"""

EASY, MEDIUM, HARD = "easy", "medium", "hard"

# area: level: (topic, points, words)
TOPICS: dict[str, dict[str, list[tuple[str, list[str], list[str]]]]] = {
    "general": {
        EASY: [
            (
                "What do you like most about your hometown?",
                ["Where it is and how big it is", "One place or food that visitors should try", "One thing you would change"],
                ["crowded: full of people", "peaceful: quiet and calm", "known for: famous because of"],
            ),
            (
                "Which meal could you eat every day?",
                ["What is in it", "Who makes it, or where you eat it", "The memory or feeling that comes with it"],
                ["spicy: hot in taste", "homemade: made at home", "comfort food: food that makes you feel good"],
            ),
            (
                "Who inspires you, and why?",
                ["Who they are to you", "One thing they did that you admire", "What you do differently because of them"],
                ["admire: respect and like", "determined: not giving up", "role model: someone you want to be like"],
            ),
            (
                "Which festival do you enjoy most?",
                ["What people do on that day", "Who you spend it with", "What it means to you"],
                ["celebrate: enjoy a special day", "tradition: something a family or place has always done", "get together: meet as a group"],
            ),
            (
                "What does your perfect Sunday look like?",
                ["How the day starts", "What you do, and with whom", "Why you need that kind of rest"],
                ["relax: rest and feel calm", "catch up: do or hear what you missed", "recharge: get your energy back"],
            ),
            (
                "Which place would you love to visit?",
                ["Where it is and how you heard of it", "What you would do first", "Who you would take along"],
                ["scenery: the natural view around you", "explore: go around and discover", "dream destination: the place you most want to see"],
            ),
            (
                "What skill would you like to learn next?",
                ["What the skill is", "How it would help you", "The first small step you could take"],
                ["beginner: someone who is just starting", "improve: get better", "from scratch: from the very beginning"],
            ),
            (
                "What makes someone a good friend?",
                ["They listen without judging", "They tell you the truth", "A time when a friend helped you"],
                ["loyal: always on your side", "trust: believe in someone", "be there for: help when it matters"],
            ),
        ],
        MEDIUM: [
            (
                "Is it better to learn online or in a classroom?",
                ["Online, you can stop, repeat and choose your own time", "In a classroom, you can ask at once and learn with others", "Which one works better for you, and for what"],
                ["flexible: easy to change to suit you", "distraction: something that takes your attention away", "interact: talk and work with others"],
            ),
            (
                "Do we spend too much time on our phones?",
                ["Phones help us to learn, pay and stay in touch", "Long use can take time away from sleep, study and family", "One rule that would help"],
                ["addicted: unable to stop", "screen time: hours spent looking at a screen", "balance: the right amount of each"],
            ),
            (
                "Would you rather live in a city or a village?",
                ["Cities have more jobs, colleges and hospitals", "Villages are often quieter, and people know each other", "What matters most to you at this age"],
                ["opportunity: a chance to do something good", "pollution: dirty air, water or noise", "community: people who live close and help each other"],
            ),
            (
                "Should college attendance be compulsory?",
                ["Regular classes build discipline and help weaker students", "Some students learn better alone, or need to work", "A middle way, such as a lower limit"],
                ["compulsory: something you must do", "discipline: controlling yourself", "responsible: able to be trusted with a duty"],
            ),
            (
                "Would you join a big company or a small start-up?",
                ["A big company often gives training and a steady salary", "In a start-up, you often do many kinds of work and learn fast", "Which risk you are ready to take"],
                ["stable: not likely to change suddenly", "exposure: a chance to see many things", "start-up: a new, small company that wants to grow fast"],
            ),
            (
                "Do you prefer to work alone or in a team?",
                ["Alone, you can focus and decide quickly", "A team brings more ideas and shares the work", "An example of each from your own life"],
                ["focus: give all your attention", "collaborate: work together", "share the load: divide the work"],
            ),
            (
                "Should everyone learn to cook?",
                ["It saves money, and you know what you eat", "It is a life skill for men and women alike", "Some people have no time or kitchen"],
                ["independent: able to manage without help", "healthy: good for your body", "life skill: something useful for everyone to know"],
            ),
            (
                "Books or films: which tell a better story?",
                ["A book lets you imagine and go deeper", "A film shows faces, music and places in two hours", "A story you know in both forms"],
                ["imagine: see in your mind", "plot: what happens in a story", "character: a person in a story"],
            ),
        ],
        HARD: [
            (
                "Is failure useful?",
                ["It shows you what does not work", "It only helps if you stop and learn from it", "A failure that taught you something"],
                ["setback: something that slows you down", "lesson: what you learn", "bounce back: recover after a problem"],
            ),
            (
                "Is competition good for students?",
                ["It pushes people to try harder", "Too much of it brings stress and stops people helping each other", "Competing with your own past self is a third way"],
                ["motivate: make someone want to try", "pressure: a feeling that you must succeed", "rival: someone you compete with"],
            ),
            (
                "Can money buy happiness?",
                ["Money removes many worries, such as food, rent and medicine", "It cannot replace health, friends or purpose", "How much is enough for you"],
                ["basic needs: things you cannot live without", "satisfied: happy with what you have", "purpose: the reason you do things"],
            ),
            (
                "Will artificial intelligence create more jobs than it takes?",
                ["It can take over tasks that repeat", "New tools have often created new kinds of work", "Nobody knows for sure, so learning new skills is the safe plan"],
                ["automate: make a machine do it", "adapt: change to fit something new", "replace: take the place of"],
            ),
            (
                "Is honesty always the best policy?",
                ["Lies break trust, and are hard to keep up", "The truth can be told kindly", "A case where staying silent may be better"],
                ["trust: believing that someone is honest", "tactful: careful not to hurt anyone", "consequence: what happens as a result"],
            ),
            (
                "Does talent matter more than hard work?",
                ["Talent gives a faster start", "Without practice, talent does not grow", "Someone who got far by working hard"],
                ["gifted: born with a special ability", "consistent: doing it regularly", "effort: the work you put in"],
            ),
            (
                "Should we trust first impressions?",
                ["We judge people quickly, often from clothes or speech", "Nervous people may seem worse than they are", "How you could give someone a second chance"],
                ["impression: what you think of someone at first", "judge: form an opinion", "assumption: something you believe without proof"],
            ),
            (
                "Is it better to be kind or to be right?",
                ["Being right matters when someone could get hurt", "In small things, winning can cost a friendship", "You can often be both, if you choose your words"],
                ["argument: a talk between people who disagree", "ego: how important you feel you are", "let it go: stop arguing about something"],
            ),
        ],
    },
    "software": {
        EASY: [
            (
                "What is your favourite app, and what makes it good?",
                ["The one job it does well", "It is quick and easy to use", "Something you would still improve"],
                ["user-friendly: easy to use", "feature: something an app can do", "interface: the screens and buttons you use"],
            ),
            (
                "What happens when you forget your password?",
                ["The site first checks that it is really you", "It often sends a link or a code, and you choose a new password", "Good sites do not keep the password itself, so they cannot tell you the old one"],
                ["reset: set again from the start", "verify: check that something is true", "hash: a scrambled form that cannot easily be turned back"],
            ),
            (
                "Why do apps need updates?",
                ["To fix mistakes in the code", "To close gaps that attackers could use", "To add features and work on newer phones"],
                ["bug: a mistake in a program", "security: keeping data and systems safe", "compatible: able to work together"],
            ),
            (
                "Which website do you use every day, and why?",
                ["What you do on it", "What is easy about it", "One thing that annoys you"],
                ["browse: look around on the internet", "layout: how things are placed on a page", "load: appear on the screen"],
            ),
            (
                "Describe an app that you deleted, and why.",
                ["What you wanted it for", "What went wrong or got boring", "What would bring you back"],
                ["install: put an app on your phone", "notification: a message that pops up", "storage: space to keep files"],
            ),
            (
                "What would you build if you could code anything?",
                ["Who would use it", "What problem it solves", "The first small version you would make"],
                ["idea: a thought about what to do", "prototype: a first rough version", "launch: make it ready for people to use"],
            ),
            (
                "How do you learn to use a new app?",
                ["Trying things, watching a video or asking a friend", "What you do when you get stuck", "An app that was hard to learn"],
                ["tutorial: a lesson that shows each step", "trial and error: trying until something works", "shortcut: a quicker way"],
            ),
            (
                "What makes a password a good one?",
                ["It is long and hard to guess", "You use a different one for each site", "How you remember yours without telling anyone"],
                ["unique: not used anywhere else", "guess: try to find without knowing", "password manager: an app that keeps your passwords"],
            ),
            (
                "Tell us about a time technology let you down.",
                ["What you were trying to do", "What went wrong at that moment", "How you got through it"],
                ["crash: suddenly stop working", "backup: a second copy kept safe", "offline: without the internet"],
            ),
            (
                "What is one thing that computers do better than people?",
                ["They repeat a task without getting tired", "They work through large amounts of data quickly", "One thing people still do better"],
                ["accurate: without mistakes", "repetitive: the same again and again", "task: a piece of work"],
            ),
            (
                "How would you explain the internet to a child?",
                ["It joins computers all over the world", "A page travels to you from another computer", "Something the child uses every day that needs it"],
                ["connect: join together", "server: a computer that sends things to others", "device: a phone, computer or similar machine"],
            ),
            (
                "Which game or app has the best design?",
                ["What you notice when you open it", "How it shows you what to do next", "What others could learn from it"],
                ["design: how something looks and works", "simple: easy to understand", "icon: a small picture you tap"],
            ),
            (
                "Why do people like working in software?",
                ["You can make something useful with only a computer", "There is always something new to learn", "What would interest you most"],
                ["creative: full of new ideas", "problem-solving: finding answers", "remote: working away from the office"],
            ),
            (
                "What should you do before you give away an old phone?",
                ["Save your photos and contacts", "Sign out of your accounts", "Erase everything on it"],
                ["erase: remove completely", "contacts: the people saved on your phone", "factory reset: make a phone empty, as when it was new"],
            ),
            (
                "What was your first experience with a computer?",
                ["How old you were, and where it was", "What you did on it", "What surprised you"],
                ["curious: wanting to know more", "keyboard: the keys you type on", "screen: the part that shows pictures and words"],
            ),
        ],
        MEDIUM: [
            (
                "How would you find a bug in a program?",
                ["Make the problem happen again", "Narrow down where in the code it starts", "Change one thing at a time, and test after each change"],
                ["reproduce: make it happen again", "narrow down: make the search smaller", "root cause: the real reason behind a problem"],
            ),
            (
                "Explain a database to someone who has never used a computer.",
                ["It is an organised collection of information", "It is like a register with rows and columns", "You can find or change one entry quickly, even among millions"],
                ["record: one entry, such as one student", "table: rows and columns of data", "query: a question you ask a database"],
            ),
            (
                "Why should developers test their code before users see it?",
                ["Mistakes found early are often easier to fix", "Users lose trust when an app fails", "Tests also help to show that older features still work"],
                ["test case: one thing you check", "release: give a new version to users", "regression: something that worked before and is now broken"],
            ),
            (
                "How would you explain an API to a friend?",
                ["It lets one program ask another for something", "It is like a waiter who carries your order to the kitchen", "A weather app can use one to get the forecast"],
                ["API: a set way for programs to talk to each other", "request: a message that asks for something", "response: the answer that comes back"],
            ),
            (
                "How do you learn a new programming language?",
                ["Start with a very small program", "Build something that you really want", "Read other people's code"],
                ["syntax: the rules for writing code", "practice: doing it again and again", "documentation: the official instructions"],
            ),
            (
                "Your code works on your computer but not on your friend's. Why?",
                ["The two may have different versions of something", "A file or a setting may be missing", "What you would compare first"],
                ["version: one form of a program", "environment: everything a program needs around it", "install: put a program on a computer"],
            ),
            (
                "What makes code easy to read?",
                ["Clear names for things", "Small parts that each do one job", "Comments that say why, and not only what"],
                ["readable: easy to read", "comment: a note inside the code", "structure: how the parts are arranged"],
            ),
            (
                "Why do teams use version control, such as Git?",
                ["It keeps the history of every change", "Several people can work at the same time", "You can go back when something breaks"],
                ["commit: a saved set of changes", "merge: join two sets of changes", "history: a record of what happened"],
            ),
            (
                "How would you divide a project among four students?",
                ["List all the parts first", "Match the parts to what each person can do", "Meet often, so that the parts fit together"],
                ["divide: split into parts", "deadline: the time when work must be finished", "coordinate: make people work well together"],
            ),
            (
                "A website is very slow. Where would you look first?",
                ["Is it slow for everyone, or only for you?", "Large pictures and too many requests can slow a page", "Measure before you change anything"],
                ["performance: how fast something works", "bottleneck: the part that slows everything down", "measure: find out how much"],
            ),
            (
                "How can an app work for people who cannot see well?",
                ["Larger text and strong contrast help many people", "A screen reader can read labels aloud", "Test it with people who need it"],
                ["accessible: easy for everyone to use", "contrast: a clear difference between light and dark", "screen reader: a tool that reads the screen aloud"],
            ),
            (
                "How do you decide which feature to build first?",
                ["Ask what users need the most", "Compare how useful it is with how long it takes", "Start small and see what people do"],
                ["priority: what must come first", "effort: the work that is needed", "user: a person who uses the product"],
            ),
            (
                "What would you do if you were stuck on a problem for hours?",
                ["Take a short break or explain it aloud", "Make the problem smaller", "Ask for help, and show what you have tried"],
                ["stuck: unable to go on", "approach: a way to do something", "colleague: someone you work with"],
            ),
            (
                "How do you protect your accounts online?",
                ["Turn on a second step when you sign in", "Do not open links that you did not expect", "Keep your apps up to date"],
                ["two-factor authentication: a second proof that it is you", "phishing: a fake message that steals your details", "suspicious: seeming wrong or dishonest"],
            ),
            (
                "Tell us about a project you built, or would like to build.",
                ["What it does, and for whom", "Your own part in it", "The hardest problem, and how you solved it"],
                ["challenge: something difficult", "solution: an answer to a problem", "contribute: do your part"],
            ),
        ],
        HARD: [
            (
                "Should developers let AI write their code?",
                ["It is fast at routine code", "It can be wrong and still sound sure, so someone must review it", "You need to understand the code to fix it later"],
                ["review: check carefully", "routine: ordinary and repeated", "accountable: responsible for the result"],
            ),
            (
                "Should you launch an app early, or wait until it is perfect?",
                ["Real users give feedback that you cannot guess", "A poor first version can lose people's trust", "It depends on the risk: a game is not a hospital system"],
                ["feedback: what users tell you", "minimum viable product: the simplest version worth using", "trade-off: gaining one thing by giving up another"],
            ),
            (
                "How much of our data should an app be allowed to collect?",
                ["Only what it needs to do its job", "It should ask clearly, and people should be able to say no", "Data that is never collected cannot leak"],
                ["consent: permission that you give freely", "data leak: private data getting out", "privacy: control over your own information"],
            ),
            (
                "Is a computer science degree needed to be a good developer?",
                ["A degree gives you strong basics and time to learn", "Many people learn online and by building things", "What you would look for if you were hiring"],
                ["self-taught: having learned alone", "fundamentals: the basic ideas", "portfolio: a collection of your work"],
            ),
            (
                "Should every child learn to code at school?",
                ["It teaches clear thinking, step by step", "Not every child will need it at work", "What it might push out of the school day"],
                ["logic: clear, ordered thinking", "curriculum: what a school teaches", "optional: something you can choose"],
            ),
            (
                "Should an app be free with advertisements, or paid?",
                ["Free apps reach more people", "Advertisements can annoy people and use their data", "What you would pay for yourself"],
                ["subscription: paying regularly", "revenue: money a business earns", "user experience: how it feels to use something"],
            ),
            (
                "Is it better to fix old code or to write it again?",
                ["Old code may hold many small fixes that people forget", "Starting again takes longer than it seems", "When a fresh start is worth it"],
                ["legacy: old but still in use", "rewrite: write again from the start", "maintain: keep something working"],
            ),
            (
                "Who is responsible when software harms someone?",
                ["The company that sold it", "The people who made and tested it", "The person who used it in the wrong way"],
                ["liable: responsible by law", "negligence: not taking enough care", "consequence: what happens as a result"],
            ),
            (
                "Should social media apps limit how long we use them?",
                ["A limit could protect sleep and study", "Adults may want to decide for themselves", "Who should set the limit"],
                ["addictive: hard to stop", "regulate: control with rules", "freedom: being able to choose"],
            ),
            (
                "Is it right to test unfinished software on real users?",
                ["Real use shows problems that tests miss", "People should know that it is unfinished", "Some mistakes cost more than others"],
                ["beta: an early version for testing", "transparent: open, with nothing hidden", "risk: a chance that something goes wrong"],
            ),
            (
                "Should developers work long hours to meet a deadline?",
                ["A short push can save an important launch", "Tired people make more mistakes", "Better planning could avoid it"],
                ["overtime: work after normal hours", "burnout: being tired out by too much work", "realistic: possible in real life"],
            ),
            (
                "Will AI make programming jobs better or worse?",
                ["It can take over dull, repeated work", "Beginners may get fewer easy tasks to learn from", "What people will still have to decide"],
                ["replace: take the place of", "skill: something you can do well", "adapt: change to fit something new"],
            ),
            (
                "Should companies share their code with everyone?",
                ["Others can learn from it and improve it", "A company may lose what makes it special", "Some parts could be shared and others kept"],
                ["open source: code that anyone can see and use", "competitor: a company that sells the same thing", "collaborate: work together"],
            ),
            (
                "Should we worry about AI making decisions about people?",
                ["It can be quick and treat each case in the same way", "It can copy unfair decisions from the past", "Which decisions need a person"],
                ["algorithm: a set of steps a computer follows", "bias: unfair leaning to one side", "oversight: someone checking the work"],
            ),
            (
                "Is simple software better than powerful software?",
                ["Simple tools are quick to learn", "Experts may need more than the basics", "A tool that does both well"],
                ["complex: having many parts", "beginner: someone who is just starting", "flexible: easy to change to suit you"],
            ),
        ],
    },
    "data": {
        EASY: [
            (
                "How would you show your marks over four years in a chart?",
                ["A line chart shows change over time", "Label both sides, so that anyone can read it", "A pie chart would not show the change well"],
                ["trend: the general direction of change", "axis: the line along the side or bottom of a chart", "label: a name written on a chart"],
            ),
            (
                "Where do you see data in your daily life?",
                ["Maps use it to show traffic", "Shopping and video apps use it to suggest things", "Cricket scores and player averages are data too"],
                ["pattern: something that repeats", "prediction: a guess about the future, based on facts", "track: follow and record"],
            ),
            (
                "Why do so many people use spreadsheets?",
                ["Rows and columns keep information neat", "Formulas update when a number changes", "You can sort and filter to find what you need"],
                ["formula: a rule that works out a value", "sort: put in order", "filter: show only what you want"],
            ),
            (
                "What do you count or track in your own life?",
                ["Steps, money, marks or screen time", "How you write it down", "What it has taught you"],
                ["track: follow and record", "habit: something you do regularly", "goal: something you want to reach"],
            ),
            (
                "Describe a survey you would run at your college.",
                ["What you want to find out", "Whom you would ask", "What you would do with the answers"],
                ["survey: questions asked to many people", "response: an answer", "opinion: what someone thinks"],
            ),
            (
                "Which chart do you find easiest to read, and why?",
                ["Bars, lines or a pie", "What it shows at a glance", "One that confused you"],
                ["at a glance: with one quick look", "compare: see how things are different", "bar chart: a chart that uses bars"],
            ),
            (
                "How do you use numbers when you go shopping?",
                ["Comparing prices and sizes", "Checking a discount", "Staying within a limit"],
                ["discount: a lower price", "percentage: a part of a hundred", "value for money: worth what you pay"],
            ),
            (
                "What data does your phone know about you?",
                ["Places, photos and messages", "What you find useful about that", "What you would like to keep private"],
                ["location: where you are", "private: only for you", "permission: being allowed"],
            ),
            (
                "How would you find the most popular snack in your class?",
                ["Ask everyone the same question", "Count the answers and put them in order", "Show the result in a simple chart"],
                ["popular: liked by many people", "vote: choose one of several", "result: what you find in the end"],
            ),
            (
                "Tell us about a number that surprised you.",
                ["What the number was", "Where you saw it", "Why you did not expect it"],
                ["statistic: a number that describes something", "expect: think that something will happen", "source: where information comes from"],
            ),
            (
                "How do weather forecasts help you?",
                ["Planning clothes, travel or games", "A day when the forecast was wrong", "How much you trust it"],
                ["forecast: what is likely to happen", "likely: having a good chance", "uncertain: not sure"],
            ),
            (
                "Why do people keep records?",
                ["To remember what happened", "To see whether things are changing", "A record you keep yourself"],
                ["record: information that is written down", "improve: get better", "proof: something that shows it is true"],
            ),
            (
                "How do you keep your files or notes organised?",
                ["Clear names and folders", "Throwing away what you do not need", "A time you could not find something"],
                ["organised: arranged neatly", "folder: a place to keep files", "label: a name put on something"],
            ),
            (
                "What do sports scores tell you, and what do they miss?",
                ["Who won, and by how much", "Not how hard a team tried", "A match whose score did not tell the whole story"],
                ["score: the number of points", "performance: how well someone did", "average: the total shared equally"],
            ),
            (
                "What would you like to know about the people in your town?",
                ["One question that interests you", "How you could find the answer", "Who could use that answer"],
                ["population: all the people in a place", "collect: bring together", "useful: able to help"],
            ),
        ],
        MEDIUM: [
            (
                "How can an average mislead people?",
                ["One very high or very low value can pull it", "The median, the middle value, is often fairer for salaries", "Always ask how spread out the numbers are"],
                ["median: the middle value in a sorted list", "outlier: a value far away from the others", "spread: how far apart the values are"],
            ),
            (
                "What would you do with data that has missing values?",
                ["First find out why they are missing", "Leave those rows out, or fill them with a sensible estimate", "Tell your readers what you did"],
                ["missing value: an empty place in the data", "estimate: a careful guess", "assumption: something you accept without proof"],
            ),
            (
                "How would you explain a chart to a manager in a hurry?",
                ["Start with the main result", "Give the one number that matters", "End with what you suggest doing next"],
                ["headline: the main message, said first", "insight: something useful that the data shows", "recommendation: what you advise"],
            ),
            (
                "How do you check whether a number in the news is true?",
                ["Find where it came from", "See how many people were asked, and who", "Look for a second source"],
                ["reliable: able to be trusted", "source: where information comes from", "exaggerate: make something seem bigger"],
            ),
            (
                "How would you explain a database query to a shopkeeper?",
                ["It is a question you ask your records", "Such as: which items sold most this month?", "How the answer could help the shop"],
                ["query: a question for a database", "stock: the goods a shop has", "filter: show only what you want"],
            ),
            (
                "What makes a chart misleading?",
                ["A scale that does not start at zero can make bars look very different", "Too many colours or missing labels", "How you would correct it"],
                ["misleading: giving a wrong idea", "scale: the numbers along the side", "label: a name written on a chart"],
            ),
            (
                "How would you clean a list with many repeated names?",
                ["Decide what counts as the same person", "Look for different spellings", "Keep a copy of the first list"],
                ["duplicate: the same thing twice", "spelling: how a word is written", "consistent: always the same"],
            ),
            (
                "A shop's sales fell last month. How would you find out why?",
                ["Compare with the same month last year", "Look at each product and each day", "Ask the people who work there"],
                ["decline: become less", "compare: see how things are different", "factor: one of the things that affect a result"],
            ),
            (
                "How many people should you ask in a survey?",
                ["More answers usually give a better picture", "It also matters who they are, and not only how many", "Asking only your friends would not be fair"],
                ["sample: the part of a group that you study", "represent: stand for a larger group", "random: chosen by chance"],
            ),
            (
                "How do you decide which numbers matter?",
                ["Begin with the question you want to answer", "Leave out what does not help to decide", "One number people watch too closely"],
                ["relevant: connected to the question", "metric: a number that you follow", "focus: give attention to"],
            ),
            (
                "How would you tell your boss that their idea does not fit the data?",
                ["Show the data calmly, without blame", "Say how sure you are", "Suggest another idea to test"],
                ["evidence: facts that support an idea", "tactful: careful not to hurt anyone", "alternative: another choice"],
            ),
            (
                "What is the difference between data and information?",
                ["Data is raw facts, such as a list of marks", "Information has a meaning, such as who needs help", "An example from your studies"],
                ["raw: not yet worked on", "meaning: what something tells you", "context: the facts around something"],
            ),
            (
                "How could a bus company use data to improve its service?",
                ["When and where most people travel", "Which buses are often late", "How to ask passengers what they need"],
                ["passenger: a person who travels", "route: the way from one place to another", "efficient: working well without waste"],
            ),
            (
                "Tell us about a decision you made by looking at facts.",
                ["What you had to decide", "Which facts you looked at", "Whether you would decide the same again"],
                ["decision: a choice you make", "options: the things you can choose from", "weigh up: think about both sides"],
            ),
            (
                "What would you do if you found a mistake in your own report?",
                ["Tell the people who use it, soon", "Correct it and explain what changed", "Find out how it happened"],
                ["correct: make right", "honest: telling the truth", "prevent: stop something from happening"],
            ),
        ],
        HARD: [
            (
                "Two things rise together. Does one cause the other?",
                ["Not always, it can be chance", "A third thing can cause both: hot weather makes people buy more ice cream and more sunscreen", "A fair experiment is a good way to find out"],
                ["correlation: two things changing together", "cause: make something happen", "experiment: a planned test"],
            ),
            (
                "Should a company trust data more than experience?",
                ["Data shows patterns that people miss", "Data can be old, incomplete or one-sided", "Good decisions often use both"],
                ["gut feeling: what you feel without proof", "evidence: facts that support an idea", "biased: unfairly leaning to one side"],
            ),
            (
                "Can data be unfair to people?",
                ["A system that learns from old decisions can copy old unfairness", "Some groups may be missing from the data", "Checking the results for each group helps to find it"],
                ["bias: unfair leaning to one side", "sample: the part of a group that you study", "represent: stand for a larger group"],
            ),
            (
                "Should companies pay us for our data?",
                ["They earn money from what they know about us", "Many services are free because of it", "What a fair deal would look like"],
                ["value: what something is worth", "exchange: giving one thing for another", "consent: permission that you give freely"],
            ),
            (
                "Can one number show how good a college is?",
                ["Rankings help people to compare quickly", "Teaching, friends and place are hard to measure", "What you would want to know instead"],
                ["ranking: a list from best to worst", "measure: find out how much", "oversimplify: make something seem too simple"],
            ),
            (
                "Is more data always better?",
                ["More data can show rare problems", "Poor data stays poor, however much you have", "Collecting it costs time and money"],
                ["quality: how good something is", "quantity: how much there is", "noise: data that hides the real pattern"],
            ),
            (
                "Should schools use data to predict which students will struggle?",
                ["Help could come early", "A label could stay with a child", "Who should see the prediction"],
                ["predict: say what will happen", "label: a name that is hard to lose", "intervene: step in to help"],
            ),
            (
                "Should hospitals share patient data with researchers?",
                ["It can help to find better treatments", "Names and details must be protected", "Whether patients should be asked"],
                ["anonymous: without a name", "researcher: a person who studies something", "privacy: control over your own information"],
            ),
            (
                "Do numbers ever hide the truth?",
                ["An average can hide people who are doing badly", "People choose which numbers to show", "A time numbers gave you the wrong idea"],
                ["selective: choosing only some facts", "mislead: give a wrong idea", "perspective: a way of seeing something"],
            ),
            (
                "Should you trust a report from the company that sells the product?",
                ["They know the product better than anyone", "They want you to buy it", "How you could check what it says"],
                ["independent: not controlled by others", "conflict of interest: having a reason to be unfair", "verify: check that something is true"],
            ),
            (
                "Is it fair for shops to show each person a different price?",
                ["A student discount feels fair to many people", "People may feel cheated if it is hidden", "What information they should not use"],
                ["personalised: made for one person", "transparent: open, with nothing hidden", "cheat: treat dishonestly"],
            ),
            (
                "Should people be hired by a computer score?",
                ["A score treats everyone by the same rules", "It may miss people with unusual paths", "What part a person should play"],
                ["candidate: a person who applies for a job", "criteria: the points you judge by", "potential: what someone could become"],
            ),
            (
                "Is it better to be quick or exact with data?",
                ["Some choices cannot wait", "A wrong number can be costly", "How you would say that a figure is only rough"],
                ["precise: exact", "rough: not exact", "deadline: the time when work must be finished"],
            ),
            (
                "Should people be able to delete everything a company knows about them?",
                ["It gives people control", "Some records are needed, for example for payments", "How simple it should be"],
                ["delete: remove for good", "right: something you are allowed by law", "retain: keep"],
            ),
            (
                "Can data tell us what makes people happy?",
                ["Surveys can ask many people", "Happiness means different things to each person", "What you would ask"],
                ["well-being: feeling healthy and happy", "subjective: based on feelings", "insight: something useful that you learn"],
            ),
        ],
    },
    "sales": {
        EASY: [
            (
                "Describe a time you changed someone's mind.",
                ["What they thought at first", "What you said or showed them", "What they decided in the end"],
                ["persuade: make someone agree by giving reasons", "point of view: how someone sees it", "convince: make someone believe"],
            ),
            (
                "What makes you trust a shopkeeper?",
                ["They are honest about what a product cannot do", "They listen before they suggest anything", "They still help you after you have paid"],
                ["honest: telling the truth", "reputation: what people say about you", "after-sales service: help after you buy"],
            ),
            (
                "How would you sell a simple pen?",
                ["First ask what they write, and how often", "Turn a feature into a benefit for them", "End by asking if they would like to buy it"],
                ["need: what the customer is looking for", "feature: what a product has", "benefit: how it helps the customer"],
            ),
            (
                "Describe something you bought because someone explained it well.",
                ["What it was", "What the person said", "Whether you were happy with it later"],
                ["explain: make clear", "convinced: sure that something is right", "purchase: something you buy"],
            ),
            (
                "What kind of shop would you like to work in, and why?",
                ["What it sells", "The customers you would meet", "What you would learn"],
                ["customer: a person who buys", "display: how things are shown", "assist: help"],
            ),
            (
                "Tell us about your favourite thing to recommend to friends.",
                ["What it is", "Who would like it", "Why you like it so much"],
                ["recommend: say that something is good", "worth it: good enough for the price", "suit: be right for someone"],
            ),
            (
                "How do you greet a customer in a shop?",
                ["A smile and a short hello", "Give them time to look around", "Ask how you can help"],
                ["greet: say hello", "polite: having good manners", "welcome: make someone feel comfortable"],
            ),
            (
                "What makes you leave a shop without buying?",
                ["Long queues or pushy staff", "Prices that are not clear", "What would have made you stay"],
                ["pushy: trying too hard to make you buy", "queue: a line of people waiting", "impatient: not able to wait calmly"],
            ),
            (
                "How do you bargain at a market?",
                ["Know what it usually costs", "Stay friendly and smile", "Be ready to walk away"],
                ["bargain: talk to get a lower price", "offer: the price you suggest", "deal: something both sides agree on"],
            ),
            (
                "How would you sell your old bicycle or phone?",
                ["Say honestly what condition it is in", "Choose a fair price", "Where you would find a buyer"],
                ["second-hand: used before by someone else", "condition: how good or bad something is", "buyer: a person who buys"],
            ),
            (
                "What do good salespeople have in common?",
                ["They listen well", "They know what they sell", "Someone you met who was good at it"],
                ["patient: able to wait calmly", "knowledge: what you know", "friendly: kind and easy to talk to"],
            ),
            (
                "Tell us about a time you waited for a sale to buy something.",
                ["What you wanted", "How much you saved", "Whether it was worth the wait"],
                ["sale: a time when prices are lower", "save: spend less", "budget: a plan for your money"],
            ),
            (
                "Which would you rather sell: food, clothes or phones?",
                ["What you know about it", "What customers would ask you", "What would be difficult"],
                ["product: something that is sold", "demand: how much people want something", "trend: what is popular now"],
            ),
            (
                "How do you ask for something politely?",
                ["Choose a good moment", "Say why you need it", "Say thank you, even if the answer is no"],
                ["request: ask for something", "polite: having good manners", "grateful: feeling thankful"],
            ),
            (
                "What is something you have sold, or helped to sell?",
                ["What it was and who bought it", "What you said to people", "What you learned"],
                ["stall: a small shop with an open front", "profit: the money left after costs", "experience: what you learn by doing"],
            ),
        ],
        MEDIUM: [
            (
                "A customer says your product costs too much. What do you say?",
                ["Ask what they are comparing it with", "Talk about its value over time, not only its price", "Offer a smaller option before you offer a discount"],
                ["objection: a reason not to buy", "value: what it is worth to the customer", "discount: a lower price"],
            ),
            (
                "How do you keep going when customers say no all day?",
                ["A no is often about their needs or timing, and not about you", "Ask what stopped them, and learn from it", "Count what you control, such as the calls you make"],
                ["rejection: being told no", "resilience: staying strong after problems", "follow up: contact someone again"],
            ),
            (
                "Why do businesses work hard to keep the customers they have?",
                ["They already know and trust you, so selling to them is often cheaper", "They can buy again and again", "Happy customers often tell their friends"],
                ["loyalty: staying with one company", "referral: a customer sent by another customer", "retention: keeping your customers"],
            ),
            (
                "How would you find your first ten customers?",
                ["Start with people who already have the problem", "Ask them to tell others", "What you would say in the first minute"],
                ["lead: a person who may buy", "contact: get in touch with", "network: the people you know"],
            ),
            (
                "How do you begin a call with someone who does not know you?",
                ["Say who you are and why you are calling", "Ask if they have a minute", "What you would do if they say no"],
                ["introduce: say who you are", "purpose: the reason for something", "interrupt: stop someone while they are busy"],
            ),
            (
                "A customer wants to think about it. What do you say?",
                ["Agree that it is a sensible idea", "Ask what they still want to know", "Agree when you will talk again"],
                ["hesitate: wait before deciding", "concern: a worry", "follow up: contact someone again"],
            ),
            (
                "How do you explain a costly product to someone with a small budget?",
                ["Ask what they need the most", "Show what it saves or how long it lasts", "Offer something cheaper if it fits better"],
                ["budget: the money you can spend", "afford: have enough money for", "last: stay useful for a long time"],
            ),
            (
                "What questions would you ask before you sell someone a laptop?",
                ["What they will use it for", "What they did not like about the old one", "How much they want to spend"],
                ["requirement: something that is needed", "purpose: what it is for", "suitable: right for someone"],
            ),
            (
                "How do you win back an unhappy customer?",
                ["Listen to the whole story", "Put it right quickly", "Check later that they are happy"],
                ["win back: get again after losing", "apologise: say sorry", "trust: believing in someone"],
            ),
            (
                "You missed your target this month. What do you do next?",
                ["Look honestly at what happened", "Talk to your manager early", "Choose one thing to change"],
                ["target: the amount you must sell", "review: look at again", "improve: get better"],
            ),
            (
                "How is selling to a company different from selling to one person?",
                ["Often more than one person has to agree", "It can take longer", "What a company worries about"],
                ["decision-maker: the person who can say yes", "contract: a written agreement", "process: the steps from start to end"],
            ),
            (
                "Why do stories help to sell things?",
                ["People can see themselves in a story", "A story is easier to remember than a list", "A story about something you own"],
                ["relate to: feel that something is like your life", "memorable: easy to remember", "example: one case that shows an idea"],
            ),
            (
                "How would you train a new person in your shop?",
                ["Show them first, and then watch them try", "Teach them what customers ask the most", "Give praise and one tip at a time"],
                ["train: teach someone to do a job", "tip: a small piece of advice", "observe: watch carefully"],
            ),
            (
                "How do you say no to a discount?",
                ["Thank them for asking", "Say why the price is fair", "Offer something else that helps"],
                ["firm: not changing your mind", "fair: right for both sides", "extra: more than usual"],
            ),
            (
                "What would you do if a customer knew more than you?",
                ["Say so, and show interest", "Ask what matters to them", "Learn about it before the next time"],
                ["expert: someone who knows a lot", "humble: not thinking you are better than others", "admit: say that something is true"],
            ),
        ],
        HARD: [
            (
                "Should a salesperson ever tell a customer not to buy?",
                ["A product that does not fit leads to returns and complaints", "Honest advice can win the next sale", "Targets make this hard to do"],
                ["long-term: over many months or years", "mis-selling: selling something that is wrong for the customer", "target: the amount you must sell"],
            ),
            (
                "Are sales targets good for customers?",
                ["Targets give a team energy and direction", "Pressure can make people sell what nobody needs", "Targets could also count how happy customers are"],
                ["incentive: a reward for doing something", "commission: extra pay for each sale", "pressure: a strong push to do something"],
            ),
            (
                "Will online shopping replace salespeople?",
                ["Simple, cheap things sell well without anyone's help", "For costly or complex things, many people still want advice", "Many salespeople now work by phone, chat and video"],
                ["convenience: being quick and easy", "complex: having many parts, hard to understand", "personal touch: friendly, individual attention"],
            ),
            (
                "Is it wrong to make people want things they do not need?",
                ["People can decide for themselves", "Clever selling can push people into debt", "Where you would draw the line"],
                ["persuade: make someone agree by giving reasons", "manipulate: control in an unfair way", "debt: money that you owe"],
            ),
            (
                "Is a good product more important than a good salesperson?",
                ["A good product brings people back", "Nobody buys what they have never heard of", "An example you have seen"],
                ["reputation: what people say about you", "effort: the work you put in", "succeed: do well"],
            ),
            (
                "Should salespeople be paid only for what they sell?",
                ["It rewards people who work hard", "A bad month can leave them with nothing", "How it may change the way they treat customers"],
                ["commission: extra pay for each sale", "salary: fixed pay every month", "motivate: make someone want to do something"],
            ),
            (
                "Should you tell a customer that a rival's product is better for them?",
                ["Honesty builds trust for a long time", "You may lose this sale", "What your manager might say"],
                ["rival: a person or company you compete with", "honest: telling the truth", "loyal: staying with one company"],
            ),
            (
                "Is it fair to raise prices when many people need something?",
                ["A higher price can bring in more supply", "People with less money suffer first", "Whether an emergency is different"],
                ["demand: how much people want something", "supply: how much there is to buy", "exploit: use someone unfairly"],
            ),
            (
                "Can anyone learn to sell?",
                ["Listening and asking can be practised", "Some people find strangers tiring", "How shy people can be good at it"],
                ["natural: born with it", "confident: sure of yourself", "technique: a way of doing something"],
            ),
            (
                "Do discounts help a business or hurt it?",
                ["They bring in new people", "Customers may wait for the next one", "When you would use one"],
                ["discount: a lower price", "short-term: for a little while", "profit: the money left after costs"],
            ),
            (
                "Is it better to have many small customers or one big one?",
                ["One big customer is simple to look after", "Losing it could end the business", "How you would balance the two"],
                ["depend on: need", "risk: a chance that something goes wrong", "stable: not likely to change suddenly"],
            ),
            (
                "Should shops say openly what is wrong with their products?",
                ["It saves both sides from trouble later", "Some buyers will walk away", "How you would say it"],
                ["flaw: something that is not perfect", "return: bring back to the shop", "openly: without hiding"],
            ),
            (
                "Should a business contact you again after you say no?",
                ["One friendly reminder can help", "Many messages feel like pressure", "What feels right to you"],
                ["reminder: a message to help you remember", "pressure: a strong push to do something", "respect: showing that someone matters"],
            ),
            (
                "Will people always want to buy from other people?",
                ["A person can listen and calm a worry", "A screen is quick and never closed", "What you still want a person for"],
                ["trust: believing in someone", "convenient: quick and easy", "human touch: friendly, personal care"],
            ),
            (
                "Is competition good for customers?",
                ["It can lower prices and bring new ideas", "Companies may cut corners to win", "An example from your town"],
                ["competition: when others sell the same thing", "quality: how good something is", "cut corners: do work badly to save money"],
            ),
        ],
    },
    "bank": {
        EASY: [
            (
                "Why should people save money?",
                ["For an emergency, such as an illness or a lost job", "To reach a goal without a loan", "Money in a savings account earns some interest"],
                ["emergency fund: money kept for sudden problems", "interest: extra money the bank pays you, or that you pay on a loan", "goal: something you want to reach"],
            ),
            (
                "How did you last pay for something, and why that way?",
                ["UPI is quick, and the money usually goes straight from your bank account", "Cash works without a phone or a network", "What made your way the best one that time"],
                ["transaction: one payment or movement of money", "PIN: a secret number that only you know", "receipt: proof that you paid"],
            ),
            (
                "What makes a visit to a bank easy?",
                ["A short queue and simple forms", "Staff who explain things in plain words", "Knowing before you go which documents to bring"],
                ["branch: a local office of a bank", "queue: a line of people waiting", "document: an official paper"],
            ),
            (
                "What was the last thing you saved money for?",
                ["What you wanted", "How long it took", "How it felt to buy it"],
                ["save up: keep money for something later", "patience: being able to wait calmly", "reward: something nice after hard work"],
            ),
            (
                "How did you learn about money as a child?",
                ["Pocket money, or watching your family", "A mistake you made", "What you would teach a child"],
                ["pocket money: small money given to a child", "spend: use money", "careful: thinking before you act"],
            ),
            (
                "Cash, card or phone: how do you like to pay?",
                ["What is quickest for you", "What feels safest", "A time it did not work"],
                ["cash: notes and coins", "contactless: paying without putting the card in", "safe: not in danger"],
            ),
            (
                "What would you do with a sudden gift of money?",
                ["What you would buy or save", "Whom you would share it with", "Why you would choose that"],
                ["invest: use money to make more", "share: give a part to others", "sensible: showing good judgement"],
            ),
            (
                "Describe a visit to a bank or an ATM.",
                ["Why you went", "What was easy or difficult", "How the staff or the machine could be better"],
                ["ATM: a machine that gives you cash", "account: where a bank keeps your money", "staff: the people who work there"],
            ),
            (
                "What makes you feel that your money is safe?",
                ["Messages that tell you about each payment", "A bank that answers when you call", "What you do yourself to protect it"],
                ["secure: safe", "alert: a message that warns you", "protect: keep safe"],
            ),
            (
                "How do you explain a savings goal to a friend?",
                ["What it is for", "How much you need, and by when", "How you will put aside a little at a time"],
                ["goal: something you want to reach", "put aside: keep for later", "regularly: again and again at set times"],
            ),
            (
                "Why do people keep money in a bank and not at home?",
                ["It is safer from theft or loss", "It is easier to send and receive", "What some people still like about cash at home"],
                ["theft: when something is stolen", "deposit: put money in", "receive: get"],
            ),
            (
                "What would you ask a bank before opening an account?",
                ["What it costs", "How much must stay in the account", "How you can get help"],
                ["fee: money you pay for a service", "minimum balance: the least money you must keep", "branch: a local office of a bank"],
            ),
            (
                "Would you like to work in a bank? Say why.",
                ["What the work is like, as you see it", "What you would be good at", "What might be hard"],
                ["responsible: able to be trusted", "accurate: without mistakes", "public: people in general"],
            ),
            (
                "How do you decide whether something is worth its price?",
                ["How often you will use it", "How long it will last", "Something that was not worth it"],
                ["worth: having a value", "last: stay useful for a long time", "regret: feel sorry about something"],
            ),
            (
                "Tell us about a time you lent or borrowed something.",
                ["What it was, and who it was for", "Whether it came back in time", "What you learned"],
                ["lend: give for a short time", "borrow: take for a short time", "return: give back"],
            ),
        ],
        MEDIUM: [
            (
                "How is a savings account different from a current account?",
                ["A savings account is for personal money, and it earns interest", "A current account is for businesses that make many payments", "A current account usually earns no interest"],
                ["deposit: put money in", "withdraw: take money out", "balance: the money in the account now"],
            ),
            (
                "Why do banks ask for KYC documents?",
                ["KYC means Know Your Customer", "The documents show who you are and where you live", "This helps to stop banks being used for money laundering"],
                ["identity: who you are", "fraud: tricking people to get money", "money laundering: hiding where illegal money came from"],
            ),
            (
                "A customer gave their OTP to a stranger. What should they do?",
                ["Call the bank at once, to block the card or account", "Report it on 1930, the cyber crime helpline, and at cybercrime.gov.in", "Never share an OTP again, not even with bank staff"],
                ["OTP: a password that works only once", "block: stop it from being used", "scam: a dishonest trick to get money"],
            ),
            (
                "How would you help an older customer who is afraid of mobile banking?",
                ["Ask what worries them", "Show one small thing at a time", "Teach them what never to share"],
                ["nervous: a little afraid", "patient: able to wait calmly", "step by step: one small thing after another"],
            ),
            (
                "There is a long queue, and a customer is angry. What do you do?",
                ["Say sorry for the wait", "Find out if it is something quick", "Tell them honestly how long it will take"],
                ["queue: a line of people waiting", "calm: not angry or worried", "estimate: a careful guess"],
            ),
            (
                "How do you explain interest to someone new?",
                ["A loan costs extra, and savings can earn extra", "Use a small sum as an example", "Ask them to say it back in their own words"],
                ["interest: extra money paid on savings or a loan", "loan: money you borrow and pay back", "example: one case that shows an idea"],
            ),
            (
                "Why must bank staff keep customers' details private?",
                ["Money is personal", "Details can be used to cheat people", "What you would say to a friend who asks"],
                ["confidential: secret, not to be shared", "trust: believing that someone is honest", "detail: a small piece of information"],
            ),
            (
                "How can you tell that a message from your bank is fake?",
                ["It rushes you or scares you", "It asks for a PIN, a password or an OTP", "Call the bank on the number printed on your card"],
                ["fake: not real", "urgent: needing action now", "scam: a dishonest trick to get money"],
            ),
            (
                "A customer wants a loan they may not be able to repay. What do you do?",
                ["Ask about their income and other costs", "Show what the monthly payment would be", "Suggest a smaller amount or a later date"],
                ["afford: have enough money for", "repay: pay back", "advice: what you think someone should do"],
            ),
            (
                "What would you do if you counted the cash and it did not match?",
                ["Count it again, calmly", "Go through the day's entries", "Tell your manager at once"],
                ["shortage: when there is too little", "entry: one line in a record", "report: tell someone in charge"],
            ),
            (
                "How can a young person start to save?",
                ["Begin with a small, fixed amount", "Save first, and spend what is left", "Make it automatic if you can"],
                ["habit: something you do regularly", "automatic: happening by itself", "discipline: controlling yourself"],
            ),
            (
                "How would you explain a credit card to a first-time user?",
                ["You spend now and pay the bank later", "Paying the full bill in time matters", "What can go wrong"],
                ["credit limit: the most you can spend", "due date: the last day to pay", "charge: money you must pay"],
            ),
            (
                "Why do people choose one bank over another?",
                ["How near it is, or how good its app is", "What their family uses", "What would make you change"],
                ["convenient: quick and easy", "service: the help you get", "reputation: what people say about something"],
            ),
            (
                "How do you say no to a customer who asks you to break a rule?",
                ["Stay polite and firm", "Explain what the rule protects", "Offer what you are allowed to do"],
                ["policy: a rule of the company", "firm: not changing your mind", "exception: a case where the rule does not apply"],
            ),
            (
                "How would you check a payment that looks strange?",
                ["Look at the amount, the time and the place", "Contact the customer in a safe way", "Follow the bank's steps, and do not guess"],
                ["unusual: not normal", "confirm: make sure", "suspicious: seeming wrong or dishonest"],
            ),
        ],
        HARD: [
            (
                "Should India stop using cash?",
                ["Digital payments are quick and leave a record", "Some people have no smartphone, network or practice", "Cash still works when the power or the network fails"],
                ["digital payment: paying by phone, card or internet", "access: being able to use something", "backup: something to use when the first thing fails"],
            ),
            (
                "Is it wise to take a loan for your education?",
                ["A good course can lead to a better income", "The loan must be paid back with interest, even if a job comes late", "Compare the cost of the course with the salary you can expect"],
                ["repay: pay back", "EMI: a fixed amount you pay each month", "interest rate: the cost of a loan, as a percentage"],
            ),
            (
                "How can a bank refuse a loan and still keep the customer?",
                ["Give the real reason, politely and in private", "Explain what could change it, such as a better credit score", "Suggest another option, such as a smaller loan"],
                ["credit score: a number that shows how well you repay", "eligible: allowed, because you meet the rules", "alternative: another choice"],
            ),
            (
                "Should banks close small branches and move online?",
                ["Online banking is open at any hour", "Some people need a person to help them", "What a village would lose"],
                ["rural: in the countryside", "digital: using computers or phones", "access: being able to use something"],
            ),
            (
                "Who should pay when a customer is tricked by a scam?",
                ["The customer was cheated, and did not mean harm", "The bank may have missed a warning", "How the rule would change people's behaviour"],
                ["victim: a person who is harmed", "liability: being responsible for a loss", "prevent: stop something from happening"],
            ),
            (
                "Is it good that borrowing money has become so easy?",
                ["People can deal with an emergency quickly", "It is easy to borrow more than you can repay", "What apps should have to show you"],
                ["impulse: a sudden wish", "debt: money that you owe", "consequence: what happens as a result"],
            ),
            (
                "Should banks refuse to lend to companies that harm nature?",
                ["Money decides what gets built", "Workers in those companies need jobs", "Who decides what counts as harm"],
                ["environment: the natural world", "responsibility: a duty to act well", "transition: a slow change"],
            ),
            (
                "Should young people take risks with their savings?",
                ["They have many years to recover from a loss", "A loss can hurt when you have little", "What they should know first"],
                ["risk: a chance that something goes wrong", "recover: get back to normal", "cautious: careful to avoid danger"],
            ),
            (
                "Is a bank job better than a job in a start-up?",
                ["One may feel steadier", "The other may teach you more kinds of work", "What matters most to you now"],
                ["steady: not changing much", "growth: getting bigger or better", "priority: what matters most"],
            ),
            (
                "Should a bank tell customers about cheaper products it sells?",
                ["It is honest, and customers remember it", "The bank may earn less", "How you would want to be treated"],
                ["disclose: say openly", "loyalty: staying with one company", "fair: right for both sides"],
            ),
            (
                "Would the world be better without cash?",
                ["Fewer notes to carry, count and lose", "Every payment could be seen by someone", "Who would be left out"],
                ["trace: follow back", "exclude: leave out", "anonymous: without a name"],
            ),
            (
                "Is it ever right for a bank to break its own rules to help someone?",
                ["Rules treat everyone the same", "Some cases are truly special", "Who should be allowed to decide"],
                ["exception: a case where the rule does not apply", "judgement: deciding wisely", "equal: the same for everyone"],
            ),
            (
                "Should schools teach children how to use a bank?",
                ["They will need it as adults", "Families do this in different ways", "One lesson you would give"],
                ["financial: about money", "independent: able to do things alone", "curriculum: what a school teaches"],
            ),
            (
                "Can a computer judge whether someone deserves a loan?",
                ["It is quick, and does not get tired", "It may not know a person's full story", "How someone could question the answer"],
                ["approve: say yes to", "bias: unfair leaning to one side", "appeal: ask for a decision to be looked at again"],
            ),
            (
                "Is it better to rent a home or to borrow and buy one?",
                ["Renting lets you move easily", "Buying costs more at the start, but it becomes yours", "What fits your life now"],
                ["rent: pay to use a home", "own: have as yours", "commitment: something you must keep doing"],
            ),
        ],
    },
    "support": {
        EASY: [
            (
                "Describe the best service you have ever received.",
                ["What you needed", "What the person did for you", "Why you still remember it"],
                ["prompt: quick, without delay", "attentive: listening and noticing", "go the extra mile: do more than you have to"],
            ),
            (
                "How do you stay calm when someone is angry?",
                ["Slow down and take a breath", "Remember that they are angry about the problem", "Let them finish before you speak"],
                ["patience: being able to wait calmly", "take it personally: feel that it is about you", "calm down: become less angry"],
            ),
            (
                "Explain to an older person how to connect a phone to Wi-Fi.",
                ["Open the settings and turn on Wi-Fi", "Choose the name of the right network", "Type the password, and check that a page opens"],
                ["network: a connection between devices", "settings: where you change how a phone works", "step by step: one small thing after another"],
            ),
            (
                "Tell us about a time you helped someone who was confused.",
                ["What they did not understand", "How you explained it", "How they felt afterwards"],
                ["confused: not understanding", "explain: make clear", "relieved: happy that a problem is over"],
            ),
            (
                "How do you like to get help: by phone, chat or in person?",
                ["What is good about it", "When you choose another way", "A time it went badly"],
                ["in person: face to face", "instant: at once", "convenient: quick and easy"],
            ),
            (
                "What do you say when someone thanks you?",
                ["A few phrases you use", "How it feels to be thanked", "A thank-you you still remember"],
                ["appreciate: be thankful for", "gratitude: the feeling of being thankful", "reply: an answer"],
            ),
            (
                "Describe a time you had to wait a long time for help.",
                ["What you needed", "How you passed the time", "What they could have done better"],
                ["on hold: waiting on the phone", "frustrated: annoyed because you cannot do something", "update: the latest news"],
            ),
            (
                "What makes a voice on the phone pleasant?",
                ["A calm speed and clear words", "You can hear a smile", "What makes you want to hang up"],
                ["tone: the feeling in a voice", "clear: easy to understand", "hang up: end a phone call"],
            ),
            (
                "How do you explain directions to your home?",
                ["Start from a place that everyone knows", "Give one step at a time", "Mention something they will see on the way"],
                ["landmark: something easy to see and know", "turn: change direction", "nearby: not far away"],
            ),
            (
                "How do you help a friend who is upset?",
                ["Listen before you give advice", "Ask what would help", "Something small that you can do"],
                ["upset: sad or worried", "comfort: make someone feel better", "support: help someone"],
            ),
            (
                "What is the best way to say sorry?",
                ["Say what you did", "Do not make excuses", "Say how you will put it right"],
                ["sincere: really meaning it", "excuse: a reason that hides the fault", "mistake: something done wrong"],
            ),
            (
                "Which company has treated you well?",
                ["What you needed from them", "What they did", "Whether you told others"],
                ["service: the help you get", "response: an answer or action", "satisfied: happy with the result"],
            ),
            (
                "What do you do when you do not understand someone?",
                ["Ask them to say it more slowly", "Repeat what you did understand", "A time when this happened to you"],
                ["repeat: say again", "pardon: a polite way to ask again", "patient: able to wait calmly"],
            ),
            (
                "Explain how to make a cup of tea, step by step.",
                ["What you need", "What to do first, next and last", "The part people get wrong"],
                ["ingredient: something you put in food or drink", "boil: heat until it bubbles", "instructions: words that tell you how"],
            ),
            (
                "What small thing can make a stranger's day better?",
                ["A smile, or holding a door", "Something someone did for you", "Why it matters"],
                ["kindness: being good to others", "stranger: a person you do not know", "gesture: a small act that shows a feeling"],
            ),
        ],
        MEDIUM: [
            (
                "A customer is shouting about a late delivery. What do you do?",
                ["Listen first, and say sorry for the trouble", "Check the order and give a real date", "Say what you will do, then follow up"],
                ["apologise: say sorry", "reassure: make someone less worried", "delay: when something is late"],
            ),
            (
                "How do you tell a customer that you cannot help?",
                ["Say it clearly, without false hope", "Give the reason in simple words", "Offer what you can do, or who else can help"],
                ["policy: a rule of the company", "alternative: another choice", "unfortunately: a polite way to begin bad news"],
            ),
            (
                "A customer asks something you do not know. What do you do?",
                ["Say honestly that you will find out", "Ask a colleague, or look it up", "Tell them when you will reply, and keep that promise"],
                ["find out: get the answer", "transfer: pass a call to someone else", "get back to: reply later"],
            ),
            (
                "A customer keeps repeating the same complaint. What do you do?",
                ["They may feel that nobody has heard them", "Say the problem back in your own words", "Tell them exactly what happens next"],
                ["acknowledge: show that you have heard", "summarise: say the main points", "complaint: saying that something is wrong"],
            ),
            (
                "How do you help two customers at the same time?",
                ["Greet both, so that nobody feels ignored", "Deal with the quicker one if it is fair", "Say when you will be back"],
                ["prioritise: decide what comes first", "ignore: give no attention", "juggle: do several things at once"],
            ),
            (
                "How do you explain something technical without hard words?",
                ["Compare it with something from daily life", "Give one step at a time", "Check that they are with you"],
                ["technical: needing special knowledge", "simplify: make easier", "comparison: saying how two things are alike"],
            ),
            (
                "Your company made a mistake. How do you tell the customer?",
                ["Say sorry early, and in plain words", "Say what went wrong without blaming a colleague", "Say how you will put it right"],
                ["admit: say that something is true", "blame: say that someone caused it", "refund: money given back"],
            ),
            (
                "What do you do after a very difficult call?",
                ["Take a breath before the next one", "Talk to a colleague", "Write down what you learned"],
                ["stressful: making you worried and tired", "recover: feel well again", "let go: stop thinking about"],
            ),
            (
                "A customer is in a hurry, but the steps are long. How do you help?",
                ["Tell them how long it will take", "Do the most important part first", "Offer to finish the rest later"],
                ["urgent: needing action now", "process: the steps from start to end", "essential: very important"],
            ),
            (
                "How do you keep a promise to a customer when others must do the work?",
                ["Promise only what you can control", "Check with the others before the time is up", "Tell the customer early if it will be late"],
                ["commitment: a promise to do something", "remind: help someone remember", "on time: not late"],
            ),
            (
                "How would you write a good reply to an angry email?",
                ["Wait until you are calm", "Answer the real question first", "Read it once more before you send it"],
                ["professional: polite and right for work", "tone: the feeling in your words", "draft: a first version"],
            ),
            (
                "How do you know whether a customer is really happy?",
                ["Ask one simple question at the end", "Listen to how they say it", "See whether they come back"],
                ["feedback: what customers tell you", "genuine: real", "satisfied: happy with the result"],
            ),
            (
                "A customer cannot describe the problem. What do you ask?",
                ["What they were trying to do", "What they saw on the screen", "When it last worked"],
                ["describe: say what something is like", "clue: something that helps you find the answer", "screenshot: a picture of the screen"],
            ),
            (
                "How do you help someone who speaks little English?",
                ["Use short sentences and simple words", "Show it, or send it in writing", "Find a colleague who speaks their language"],
                ["language barrier: when people do not share a language", "translate: put into another language", "gesture: a movement that shows meaning"],
            ),
            (
                "What would you tell a new person on their first day in support?",
                ["It is fine to say that you will find out", "Listen more than you talk", "A mistake that everyone makes at the start"],
                ["advice: what you think someone should do", "normal: usual", "encourage: give someone confidence"],
            ),
        ],
        HARD: [
            (
                "Is the customer always right?",
                ["Every complaint can teach you something", "Some demands are unfair, and staff should not be abused", "The problem can be real even if the demand is not fair"],
                ["reasonable: fair and sensible", "boundary: a limit on what you accept", "demand: something a person strongly asks for"],
            ),
            (
                "Should chatbots replace support staff?",
                ["They answer simple questions at any hour", "They can struggle with unusual or emotional problems", "A good one passes you to a person when it is stuck"],
                ["automate: make a machine do it", "empathy: understanding how someone feels", "hand over: pass to someone else"],
            ),
            (
                "Is it better to solve a problem fast or fully?",
                ["A quick reply makes the customer less worried", "Half a solution brings the same customer back", "You can give a quick fix now and a full one later"],
                ["temporary: for a short time", "permanent: for good", "resolve: solve completely"],
            ),
            (
                "Should you ever end a call with a rude customer?",
                ["Nobody should have to accept abuse", "A warning first gives them a chance", "What a company owes its staff"],
                ["abusive: very rude or cruel", "warning: telling someone what may happen", "dignity: being treated with respect"],
            ),
            (
                "Is it better to follow the script or to speak freely?",
                ["A script keeps facts right", "Customers can hear when words are read out", "How to mix the two"],
                ["script: words written for you to say", "natural: like normal speech", "consistent: always the same"],
            ),
            (
                "Should support workers be judged by how many calls they take?",
                ["Short waits matter to customers", "Speed can lead to poor answers", "What else you would measure"],
                ["target: a number you must reach", "quality: how good something is", "rush: do too quickly"],
            ),
            (
                "Should companies hide their phone number and make you use a chatbot?",
                ["It saves money and answers simple things fast", "Some problems need a person", "What they should tell you at the start"],
                ["frustrating: making you annoyed", "option: something you can choose", "transparent: open, with nothing hidden"],
            ),
            (
                "Do customers have too much power because of online reviews?",
                ["A review can warn others and improve a business", "A false one can hurt honest people", "What a good answer to a bad review looks like"],
                ["review: what a buyer writes about a product", "reputation: what people say about you", "unfair: not right or equal"],
            ),
            (
                "Should you tell a customer the truth if it makes your company look bad?",
                ["Hiding it can cost more trust later", "You may not know the whole story", "How to be honest and still loyal"],
                ["loyal: always on your side", "honest: telling the truth", "reputation: what people say about you"],
            ),
            (
                "Is good service worth paying more for?",
                ["Help at the right moment saves time", "Many people only look at the price", "Where you would pay extra"],
                ["value: what something is worth", "premium: extra money for something better", "priority: what matters most"],
            ),
            (
                "Should support staff be allowed to give refunds without asking a manager?",
                ["Problems get solved at once", "Some people may misuse it", "A limit that could work"],
                ["refund: money given back", "authority: the power to decide", "misuse: use in a wrong way"],
            ),
            (
                "Can kindness be taught at work?",
                ["People copy what their managers do", "You cannot train someone to care", "What helped you to be kinder"],
                ["attitude: how you think and behave", "role model: someone you want to be like", "genuine: real"],
            ),
            (
                "Should a company always give its customers what they ask for?",
                ["Customers know their own problem best", "What they ask for may not solve it", "How to find out what they need"],
                ["request: something you ask for", "underlying: the real reason below", "assume: think without proof"],
            ),
            (
                "Would you work night shifts in support for more pay?",
                ["The nights may be quieter", "Sleep and family life can suffer", "What pay would make it worth it"],
                ["shift: a set time of work", "routine: what you usually do", "sacrifice: something you give up"],
            ),
            (
                "Should a customer have to talk to an AI without being told?",
                ["It may help just as well", "People like to know who is listening", "How you would feel if you found out"],
                ["honest: telling the truth", "deceive: make someone believe a lie", "inform: tell"],
            ),
        ],
    },
    "marketing": {
        EASY: [
            (
                "Describe an advertisement that you still remember.",
                ["What it showed", "How it made you feel", "Whether you remember the brand too"],
                ["slogan: a short line that sells a brand", "memorable: easy to remember", "catchy: easy to remember and nice to hear"],
            ),
            (
                "Which brand do you like, and why?",
                ["What it sells, and how you found it", "What it does better than others", "What could make you leave it"],
                ["brand: a company's name and image", "quality: how good something is", "loyal: staying with one brand"],
            ),
            (
                "How do you decide what to buy online?",
                ["Reviews and ratings, though some can be fake", "What friends suggest", "Price, delivery time and how easy it is to return"],
                ["review: what a buyer writes about a product", "rating: a score, such as four stars", "recommend: say that something is good"],
            ),
            (
                "What is the best shop sign or poster you have seen?",
                ["Where it was", "What it said or showed", "Why it worked on you"],
                ["poster: a large printed notice", "attract: make people come closer", "eye-catching: easy to notice"],
            ),
            (
                "Which advertisement annoys you the most?",
                ["What happens in it", "How often you see it", "How you would change it"],
                ["annoying: making you a little angry", "repetitive: the same again and again", "skip: jump past"],
            ),
            (
                "Describe your favourite packet, bottle or box.",
                ["How it looks and feels", "What it tells you about the product", "Whether you kept it"],
                ["packaging: what a product comes in", "design: how something looks and works", "recognise: know when you see it"],
            ),
            (
                "How would you name a new tea shop?",
                ["Who will come there", "The feeling you want to give", "Two names, and the one you prefer"],
                ["name: what something is called", "meaning: what a word tells you", "unique: not like any other"],
            ),
            (
                "Which song from an advertisement do you remember?",
                ["What it was for", "When you heard it", "Why it stays in your head"],
                ["tune: the music of a song", "catchy: easy to remember and nice to hear", "jingle: a short song for a brand"],
            ),
            (
                "Whose posts do you enjoy online, and why?",
                ["What they post about", "What makes them different", "What you have learned from them"],
                ["content: what is posted online", "follow: choose to see someone's posts", "authentic: real and honest"],
            ),
            (
                "How would you invite people to your birthday party?",
                ["What you would write", "What would make them excited", "How you would send it"],
                ["invitation: asking someone to come", "excited: very happy about what will come", "guest: a person who is invited"],
            ),
            (
                "Tell us about something you bought because of a friend.",
                ["What the friend said", "Why you believed them", "Whether you told others too"],
                ["influence: change how someone thinks", "recommend: say that something is good", "trust: believe in someone"],
            ),
            (
                "Which colours would you choose for a sweet shop, and why?",
                ["What the colours make you feel", "Which colours you would avoid", "How the shop would look from the street"],
                ["bright: strong and easy to see", "mood: how you feel", "match: look good together"],
            ),
            (
                "What makes you stop and watch a short video?",
                ["The first few seconds", "A question or a surprise", "One you watched again"],
                ["hook: the part that catches your attention", "surprise: something you did not expect", "scroll: move down the screen"],
            ),
            (
                "How would you describe your town to a tourist?",
                ["One sentence that makes them curious", "Three things to see or eat", "The best time to come"],
                ["tourist: a person who visits a place", "attraction: something people come to see", "local: from that place"],
            ),
            (
                "Which product would you like to advertise?",
                ["Why you like it", "Who should know about it", "The first thing you would say"],
                ["advertise: tell people about something you sell", "customer: a person who buys", "promote: tell people about something"],
            ),
        ],
        MEDIUM: [
            (
                "How would you promote a college event with no money?",
                ["Find out who should come, and where they spend time", "Ask clubs and class groups to share it", "Give one clear message with the date, the place and a reason to come"],
                ["promote: tell people about something", "audience: the people you want to reach", "word of mouth: people telling each other"],
            ),
            (
                "How do you know whether an advertisement worked?",
                ["Set a goal before it starts", "Compare sales or sign-ups before and after", "Many likes do not always mean many sales"],
                ["measure: find out how much", "reach: how many people saw it", "conversion: when a viewer becomes a buyer"],
            ),
            (
                "Why should you know your audience before you advertise?",
                ["Different people care about different things", "It tells you where to advertise", "It saves money, because you reach fewer wrong people"],
                ["target audience: the people you want as customers", "relevant: important to that person", "channel: a way to reach people, such as Instagram or radio"],
            ),
            (
                "How would you sell umbrellas in a dry month?",
                ["Think of other uses, such as shade", "Offer a lower price before the rain", "What picture you would show"],
                ["season: a time of the year", "creative: full of new ideas", "offer: a special price or gift"],
            ),
            (
                "What would you post to get people to visit a new bakery?",
                ["A picture that makes them hungry", "Where it is and when it opens", "A reason to come this week"],
                ["post: something you share online", "tempting: making you want it", "opening offer: a special deal for the first days"],
            ),
            (
                "How do you write a message that people read to the end?",
                ["Begin with what matters to them", "Keep it short", "End with one clear thing to do"],
                ["attention: watching or listening with care", "brief: short", "call to action: words that tell people what to do"],
            ),
            (
                "How would you find out what students want from a college canteen?",
                ["Ask in person and with a short form", "Watch what sells out first", "What you would change after that"],
                ["survey: questions asked to many people", "observe: watch carefully", "preference: what you like more"],
            ),
            (
                "How would you choose a famous person for an advertisement?",
                ["People should connect them with the product", "What they say and do matters too", "Whether you need someone famous at all"],
                ["celebrity: a famous person", "image: how people see someone", "suitable: right for something"],
            ),
            (
                "How would you market a book to people who do not read much?",
                ["Tell them what they will feel or learn", "Share one short, strong part", "Where you would meet them"],
                ["audience: the people you want to reach", "extract: a small part of a book", "benefit: how it helps the customer"],
            ),
            (
                "A post you made got no reaction. What would you try next?",
                ["Look at the time and the first line", "Change one thing and compare", "Ask someone honest what they think"],
                ["engagement: likes, comments and shares", "experiment: try something to see what happens", "feedback: what people tell you"],
            ),
            (
                "How is a poster different from a video?",
                ["A poster has one second to speak", "A video can tell a story", "When you would choose each"],
                ["visual: using pictures", "message: what you want to say", "format: the form something takes"],
            ),
            (
                "How would you explain a brand to a shopkeeper?",
                ["It is what people think of when they hear the name", "It grows from every visit, and not only from a logo", "What their shop is known for"],
                ["brand: a company's name and image", "logo: a small sign that stands for a company", "known for: famous because of"],
            ),
            (
                "How would you spend a small budget to promote a gym?",
                ["Choose one group of people first", "Offer a free first visit", "How you would know that it worked"],
                ["budget: a plan for your money", "target: the group you want to reach", "trial: a chance to try something"],
            ),
            (
                "What can a small shop do better than a big brand?",
                ["Know its customers by name", "Change quickly", "A small shop you like"],
                ["personal: made for one person", "flexible: easy to change", "community: people who live close and help each other"],
            ),
            (
                "How would you get people to try a food they have never eaten?",
                ["Give a small free taste", "Compare it with something they know", "Let them see others enjoy it"],
                ["sample: a small free piece", "familiar: known to you", "curious: wanting to know more"],
            ),
        ],
        HARD: [
            (
                "Should influencers always say when they are paid?",
                ["Followers may think that it is honest advice", "In India, guidelines ask them to label paid posts", "Hiding it can cost them their followers' trust"],
                ["influencer: someone whose followers copy their choices", "disclose: say openly", "endorse: say publicly that a product is good"],
            ),
            (
                "Is it right to advertise to children?",
                ["Most children under 7 or 8 do not see that an advertisement wants to sell them something", "It can make them push their parents to buy", "Advertisements can also teach good habits"],
                ["influence: change how someone thinks", "vulnerable: easy to hurt or trick", "responsible: thinking about the effects"],
            ),
            (
                "Your company's post has made people angry. What do you do?",
                ["Stop other posts and find out the facts", "Say sorry in plain words, without excuses", "Say what will change, and then do it"],
                ["backlash: a strong angry reaction from many people", "apology: words that say sorry", "damage: harm that has been done"],
            ),
            (
                "Is a bad review always bad for a business?",
                ["A polite answer can impress others", "Many of them can scare people away", "How it can help to improve"],
                ["criticism: saying what is wrong", "respond: answer or react", "opportunity: a chance to do something good"],
            ),
            (
                "Should advertisements be allowed to edit how people look?",
                ["Pictures can make people dislike their own bodies", "Some editing is only about light and colour", "What a label could say"],
                ["edit: change a picture or text", "unrealistic: not like real life", "standard: what people think is normal"],
            ),
            (
                "Should brands speak about social issues?",
                ["They reach many people", "It can look like a way to sell more", "What would make you believe them"],
                ["issue: a subject people care about", "sincere: really meaning it", "backlash: a strong angry reaction from many people"],
            ),
            (
                "Do advertisements tell the truth?",
                ["They choose the best side of a product", "There are rules about false claims in many places", "One you did not believe"],
                ["claim: something said to be true", "exaggerate: make something seem bigger", "sceptical: not ready to believe"],
            ),
            (
                "Is it right for companies to use what we search for to show advertisements?",
                ["The advertisements may be more useful", "It can feel as if someone is watching", "What choice people should have"],
                ["track: follow and record", "consent: permission that you give freely", "personalised: made for one person"],
            ),
            (
                "Is it better to be loved by a few or known by many?",
                ["A few loyal customers come back and tell others", "More people can mean more sales", "What you would choose for your own business"],
                ["loyal: staying with one brand", "awareness: how many people know you", "niche: a small, special group"],
            ),
            (
                "Should unhealthy food be advertised during children's programmes?",
                ["Children ask for what they see", "Parents can also decide", "What rule you would make"],
                ["restrict: put a limit on", "influence: change how someone thinks", "healthy: good for your body"],
            ),
            (
                "Can a good advertisement save a bad product?",
                ["People may buy it once", "They will soon tell others the truth", "What the company should do first"],
                ["temporary: for a short time", "disappoint: be worse than people hoped", "improve: get better"],
            ),
            (
                "Is it wrong to copy a rival's successful idea?",
                ["Good ideas often grow from others", "Copying too closely is unfair, and may be illegal", "How to make it your own"],
                ["imitate: copy", "original: new, and not copied", "inspired: given an idea by something"],
            ),
            (
                "Should companies use sad stories to sell things?",
                ["Strong feelings make people remember", "It can feel like using someone's pain", "How to tell such a story with respect"],
                ["emotional: full of feeling", "exploit: use someone unfairly", "respect: showing that someone matters"],
            ),
            (
                "Will people stop watching advertisements one day?",
                ["People already skip them when they can", "Someone has to pay for free videos", "What could take their place"],
                ["avoid: stay away from", "alternative: another choice", "sponsor: a company that pays for something"],
            ),
            (
                "Should an AI be allowed to make advertisements on its own?",
                ["It can make many versions fast", "It may get facts or feelings wrong", "Who should check them"],
                ["generate: make", "supervise: watch over the work", "original: new, and not copied"],
            ),
        ],
    },
    "hr": {
        EASY: [
            (
                "What makes a good first day at work?",
                ["Someone welcomes you and shows you around", "Your desk and your login are ready", "You know whom to ask for help"],
                ["colleague: someone you work with", "onboarding: helping a new person to settle in", "introduce: tell people each other's names"],
            ),
            (
                "What kind of manager would you like to have?",
                ["Someone who says clearly what they expect", "Someone who listens and gives feedback", "Someone who trusts you to do the work"],
                ["approachable: easy to talk to", "supportive: ready to help", "feedback: telling someone how they are doing"],
            ),
            (
                "Why is listening important at work?",
                ["It can prevent mistakes and misunderstandings", "People who feel heard may share problems earlier", "Repeating it in your own words shows that you understood"],
                ["misunderstanding: when someone gets the wrong meaning", "clarify: make clear", "respect: showing that someone matters"],
            ),
            (
                "What do you look for in a teammate?",
                ["Someone who does what they promise", "Someone who can laugh at a bad day", "A teammate you remember"],
                ["reliable: someone you can depend on", "teammate: a person in your team", "cooperate: work together"],
            ),
            (
                "How do you make a new person feel welcome?",
                ["Learn their name and use it", "Show them where things are", "A time someone did this for you"],
                ["welcome: make someone feel comfortable", "include: make someone part of the group", "nervous: a little afraid"],
            ),
            (
                "What does a happy workplace look like?",
                ["People say hello and help each other", "Work is shared fairly", "What you would bring to it"],
                ["atmosphere: the feeling in a place", "cheerful: happy", "fairly: in a way that is right for everyone"],
            ),
            (
                "How do you prepare for an interview?",
                ["Learn about the company", "Practise your answers aloud", "What you do to stay calm"],
                ["prepare: get ready", "research: look for information", "confident: sure of yourself"],
            ),
            (
                "Tell us about a team you enjoyed being in.",
                ["What the team did", "Your part in it", "Why it worked so well"],
                ["role: the part you play", "achieve: reach something you wanted", "bond: a strong feeling between people"],
            ),
            (
                "What kind of work suits you best?",
                ["Alone or with people, inside or outside", "What gives you energy", "What tires you quickly"],
                ["suit: be right for someone", "strength: something you are good at", "prefer: like more"],
            ),
            (
                "How do you celebrate when a friend does well?",
                ["What you say or do", "Why it matters to them", "A time a friend celebrated you"],
                ["congratulate: say well done", "proud: pleased with what someone did", "success: doing well"],
            ),
            (
                "Why are breaks important?",
                ["A rest helps you to think again", "People talk and get to know each other", "What you like to do in a break"],
                ["break: a short rest", "refresh: give new energy", "focus: give attention to"],
            ),
            (
                "What is the best advice you have been given about work or study?",
                ["Who gave it to you", "When you used it", "Whether you would pass it on"],
                ["advice: what you think someone should do", "wise: knowing a lot about life", "follow: do what someone says"],
            ),
            (
                "How do you remember people's names?",
                ["Say the name back to them", "Connect it with something about them", "A time you forgot one"],
                ["remember: keep in your mind", "connect: join together", "embarrassed: feeling shy about a mistake"],
            ),
            (
                "What should be on the first page of a CV?",
                ["Your name, and how to reach you", "What you have studied and done", "What you would leave out"],
                ["CV: a short record of your studies and work", "skill: something you can do well", "contact details: your phone number and email"],
            ),
            (
                "Describe a rule at college or work that you like.",
                ["What the rule is", "What it stops or helps", "What would happen without it"],
                ["rule: what people must or must not do", "purpose: the reason for something", "respect: follow and value"],
            ),
        ],
        MEDIUM: [
            (
                "Two people in your team do not get along. What do you do?",
                ["Talk to each of them alone first", "Keep to the work problem, and not their personality", "Agree on what each will do, and check again later"],
                ["conflict: a serious disagreement", "neutral: not on anyone's side", "compromise: each side gives up a little"],
            ),
            (
                "How would you choose between two good candidates?",
                ["Compare both with what the job needs", "Ask both the same questions", "Look at evidence, and not at who is more like you"],
                ["candidate: a person who applies for a job", "criteria: the points you judge by", "fair: treating people equally"],
            ),
            (
                "How do you give bad news to someone at work?",
                ["Tell them in private, and soon", "Be clear and kind, and give the reason", "Give them time to respond, and say what happens next"],
                ["tactful: careful not to hurt", "in private: without others listening", "respond: answer or react"],
            ),
            (
                "How would you help a shy person to speak in a meeting?",
                ["Tell them the subject before the meeting", "Ask them something they know well", "Thank them for what they said"],
                ["shy: nervous with other people", "encourage: give someone confidence", "contribute: give your part"],
            ),
            (
                "A good worker is suddenly making mistakes. What do you do?",
                ["Talk to them in private", "Ask how things are, before you judge", "Agree on one step that could help"],
                ["concerned: worried about someone", "support: help someone", "performance: how well someone works"],
            ),
            (
                "How do you ask for a day off?",
                ["Ask as early as you can", "Say how your work will be covered", "Thank them, whatever the answer is"],
                ["leave: time away from work", "in advance: before it happens", "cover: do someone's work while they are away"],
            ),
            (
                "How would you plan a small event for your team?",
                ["Ask what people would enjoy", "Think of time, cost and food", "Make sure that everyone can join"],
                ["organise: plan and arrange", "budget: a plan for your money", "include: make someone part of the group"],
            ),
            (
                "How do you give feedback without hurting someone?",
                ["Talk about the work, and not the person", "Give a clear example", "Say what good would look like"],
                ["feedback: telling someone how they are doing", "specific: clear and exact", "constructive: meant to help"],
            ),
            (
                "Someone in your team takes credit for your work. What do you do?",
                ["Check that it was not a simple mistake", "Talk to them calmly, alone", "Show your work more openly the next time"],
                ["credit: praise for doing something", "confront: talk to someone about a problem", "calmly: without anger"],
            ),
            (
                "What questions would you ask to find out if someone is honest?",
                ["Ask about a mistake they made", "Ask what they learned from it", "Notice whether they blame others"],
                ["integrity: being honest even when nobody sees", "blame: say that someone caused it", "admit: say that something is true"],
            ),
            (
                "How do you keep a secret that worries you?",
                ["Some things must be told to keep people safe", "Ask the person if they will tell someone", "Whom you would speak to"],
                ["confidential: secret, not to be shared", "trust: believing that someone is honest", "duty: something you must do"],
            ),
            (
                "How would you explain a new rule that nobody likes?",
                ["Give the real reason", "Listen to what worries people", "Say what can and cannot change"],
                ["unpopular: not liked", "reason: why something is done", "adjust: change a little to fit"],
            ),
            (
                "How do you work with someone you do not like?",
                ["Stay polite, and talk about the work", "Find one thing you both want", "What you learned from doing it"],
                ["professional: polite and right for work", "common goal: something both people want", "tolerate: accept what you do not like"],
            ),
            (
                "What helps people to stay in a job for many years?",
                ["Fair pay, and chances to learn", "A manager who notices their work", "What would make you stay"],
                ["appreciate: be thankful for", "promotion: moving to a higher job", "loyal: staying with one company"],
            ),
            (
                "How would you help a team after a big failure?",
                ["Let people say what went wrong, without blame", "Name what did go well", "Choose one thing to do in a new way"],
                ["failure: when something does not work", "morale: how hopeful a team feels", "recover: get back to normal"],
            ),
        ],
        HARD: [
            (
                "Should companies look at your social media before they hire you?",
                ["Public posts may show behaviour that matters for the job", "They can also show things that should not matter, such as religion or health", "People should be told, and the rule should be the same for all"],
                ["private life: your life outside work", "discrimination: treating a group unfairly", "relevant: connected to the job"],
            ),
            (
                "Does working from home make a team weaker?",
                ["It saves travel time and can help people focus", "New people may get less feedback from the others", "Many companies mix both, with some days in the office"],
                ["hybrid: a mix of home and office", "isolated: alone and cut off", "flexible: easy to change"],
            ),
            (
                "Should everyone know what their colleagues earn?",
                ["It can bring unfair differences into the open", "Without reasons, it can cause jealousy", "Showing a pay range for each job is a middle way"],
                ["transparent: open, with nothing hidden", "pay gap: a difference in pay between groups", "jealousy: wanting what someone else has"],
            ),
            (
                "Should people be promoted for long service or for good results?",
                ["Long experience is worth a lot", "Results can come from newer people too", "How to be fair to both"],
                ["senior: having worked for longer", "merit: how good someone's work is", "recognise: show that you value"],
            ),
            (
                "Is it right to hire a friend?",
                ["You already know how they work", "Others may think that it is unfair", "How to do it openly"],
                ["favouritism: being unfairly kind to some people", "qualified: having the right skills", "conflict of interest: having a reason to be unfair"],
            ),
            (
                "Should every interview be the same for everyone?",
                ["The same questions make it easier to compare", "A real talk can show more of a person", "What you would keep the same"],
                ["consistent: always the same", "flexible: easy to change", "objective: based on facts and not feelings"],
            ),
            (
                "Is a four-day working week a good idea?",
                ["People get more rest", "Some work cannot stop for a day", "How a team would share the days"],
                ["productive: getting a lot done", "schedule: a plan of times", "balance: the right amount of each"],
            ),
            (
                "Should companies allow unlimited holidays?",
                ["It shows trust in people", "Some may take fewer days, because they feel guilty", "What rule would work better"],
                ["unlimited: with no end", "guilty: feeling that you did wrong", "policy: a rule of the company"],
            ),
            (
                "Should a manager be a friend to the team?",
                ["People talk more openly with someone they like", "Hard decisions become harder", "Where the line should be"],
                ["boundary: a limit on what you accept", "approachable: easy to talk to", "authority: the power to decide"],
            ),
            (
                "Is it fair to judge someone by a gap in their CV?",
                ["There can be many good reasons for it", "Asking kindly is better than guessing", "What people can learn outside a job"],
                ["gap: an empty space", "assume: think without proof", "circumstances: the facts of someone's life"],
            ),
            (
                "Should people be paid for overtime in every job?",
                ["Extra time is still work", "Some jobs are paid for results and not hours", "What happens when nobody counts the hours"],
                ["overtime: work after normal hours", "fair: right for both sides", "expectation: what people think you should do"],
            ),
            (
                "Do degrees matter more than skills when hiring?",
                ["A degree shows that someone can finish a long task", "Skills can be learned in many places", "How you would test a skill"],
                ["degree: what you get when you finish university", "ability: being able to do something", "assess: judge how well someone is doing"],
            ),
            (
                "Should workers be watched on camera?",
                ["It can protect people and goods", "Being watched can make people anxious", "What people should be told"],
                ["monitor: watch and check", "anxious: worried", "privacy: control over your own life"],
            ),
            (
                "Is it better to hire someone experienced or someone eager to learn?",
                ["Experience saves time at the start", "An eager person can grow with the job", "What the team already has"],
                ["eager: wanting something very much", "experienced: having done it before", "potential: what someone could become"],
            ),
            (
                "Should you tell your manager that you are looking for another job?",
                ["It is honest, and gives them time", "It may change how they treat you", "When you would say it"],
                ["resign: say that you are leaving your job", "notice: telling people before you leave", "considerate: thinking of others"],
            ),
        ],
    },
    "accounts": {
        EASY: [
            (
                "How do you keep track of the money you spend?",
                ["Write it down, or use an app", "Sort it into groups, such as food and travel", "Compare it with a limit each month"],
                ["budget: a plan for your money", "expense: money you spend", "keep track of: follow and record"],
            ),
            (
                "Why should you always check a bill?",
                ["An item or a price can be wrong", "Check the total and the tax", "Keep it, because you may need it to return something"],
                ["bill: a paper that shows what you must pay", "total: everything added together", "invoice: a bill that one business sends another"],
            ),
            (
                "A shopkeeper gives you too much change. What do you do?",
                ["Count it, and tell them at once", "The person at the counter may have to pay for the mistake", "Small honest acts build trust"],
                ["change: the money you get back", "cashier: the person who takes your money", "integrity: being honest even when nobody sees"],
            ),
            (
                "What do you spend most of your money on?",
                ["The biggest thing each month", "Whether you are happy with that", "One thing you could spend less on"],
                ["expense: money you spend", "necessary: something you need", "cut down: use less"],
            ),
            (
                "How would you plan the money for a trip with friends?",
                ["Travel, food and a place to stay", "A little extra for surprises", "How you would share the costs"],
                ["split: share between people", "estimate: a careful guess", "contribute: give your part"],
            ),
            (
                "How do you and your friends share a bill?",
                ["Equally, or each for their own", "What feels fair", "A funny or awkward time"],
                ["equally: the same for everyone", "owe: have to pay someone", "awkward: a little uncomfortable"],
            ),
            (
                "What is the best cheap thing you have ever bought?",
                ["What it cost and where you found it", "How long you have used it", "Why it was so good"],
                ["bargain: something good at a low price", "useful: able to help", "last: stay useful for a long time"],
            ),
            (
                "Do you write things down or keep them in your head?",
                ["What you write down", "What happens when you forget", "A method that works for you"],
                ["note: a few words to help you remember", "method: a way of doing something", "reliable: able to be trusted"],
            ),
            (
                "How do you check your work for mistakes?",
                ["Take a break and look again", "Ask someone else to read it", "A mistake you caught just in time"],
                ["double-check: check a second time", "careless: not careful", "notice: see"],
            ),
            (
                "Why is it good to pay bills on time?",
                ["You may avoid extra charges", "You do not have to worry about it", "How you remember the date"],
                ["due date: the last day to pay", "late fee: extra money for paying late", "reminder: something that helps you remember"],
            ),
            (
                "Tell us about someone you know who is careful with money.",
                ["What they do", "What you have learned from them", "What you do in a different way"],
                ["thrifty: careful not to waste money", "waste: use badly", "wise: showing good judgement"],
            ),
            (
                "What would you tell your younger self about money?",
                ["A mistake you would avoid", "A habit you would start sooner", "Something that was worth the cost"],
                ["regret: feel sorry about something", "habit: something you do regularly", "worthwhile: good enough for the time or money"],
            ),
            (
                "How do you feel about maths, and why?",
                ["What you found easy or hard", "A teacher or a moment that changed it", "Where you use it now"],
                ["subject: something you study", "calculate: work out with numbers", "confident: sure of yourself"],
            ),
            (
                "How would you run a small stall at a college fair?",
                ["What you would sell", "What it would cost to make", "How you would set the price"],
                ["cost: the money you pay to make something", "price: the money a buyer pays", "profit: the money left after costs"],
            ),
            (
                "What makes a person good at looking after money for a group?",
                ["They write everything down", "They tell the others what was spent", "A time you were trusted with money"],
                ["treasurer: the person who looks after a group's money", "trustworthy: able to be trusted", "record: information that is written down"],
            ),
        ],
        MEDIUM: [
            (
                "Explain GST to a new shopkeeper in simple words.",
                ["It is a tax on most goods and services that people buy", "A regular registered shop collects it and pays it to the government, but a shop on the composition scheme cannot charge it", "A regular shop can usually take off the GST it paid on its own purchases"],
                ["GST: Goods and Services Tax", "input tax credit: GST already paid that a regular shop can take off", "return: the form that tells the government your figures"],
            ),
            (
                "What is the difference between profit and cash?",
                ["Profit is income minus costs", "Cash is the money you really have now", "A business with a profit can still run out of cash if customers pay late"],
                ["revenue: money earned from sales", "cash flow: money coming in and going out", "on credit: buying now and paying later"],
            ),
            (
                "Two accounts do not match. How do you find the mistake?",
                ["Compare the entries with the bank statement one by one", "Look for entries that are missing, repeated or have swapped digits", "Correct it, and note what you changed"],
                ["reconcile: check that two records agree", "entry: one line in the accounts", "statement: the bank's list of payments"],
            ),
            (
                "How would you explain a budget to a friend who hates numbers?",
                ["It is a plan for your money before you spend it", "Three groups are enough to start", "It should leave room for fun"],
                ["budget: a plan for your money", "category: a group of similar things", "realistic: possible in real life"],
            ),
            (
                "A customer has not paid you for two months. What do you do?",
                ["Send a polite reminder with the details", "Call and ask if there is a problem", "Offer to take it in parts"],
                ["overdue: late to be paid", "reminder: a message to help someone remember", "instalment: one part of a payment"],
            ),
            (
                "You have three urgent tasks and one hour. How do you choose?",
                ["Ask which delay would hurt the most", "Tell the others when theirs will be ready", "Do one thing at a time"],
                ["prioritise: decide what comes first", "deadline: the time when work must be finished", "delay: when something is late"],
            ),
            (
                "What is the difference between a cost and an investment?",
                ["A cost is used up, such as today's lunch", "You expect an investment to bring something back later", "Something you see as an investment in yourself"],
                ["investment: money or time that should bring something back", "return: what you get back", "long-term: over many months or years"],
            ),
            (
                "How would you explain tax to a child?",
                ["People share the cost of things that everyone uses", "Roads and schools are examples", "Use sweets or pocket money to show it"],
                ["tax: money people pay to the government", "public: for everyone", "share: give a part"],
            ),
            (
                "How would you check a report with hundreds of numbers?",
                ["Start with the totals", "Look for a number that is far too big or small", "Compare it with last month"],
                ["total: everything added together", "unusual: not normal", "compare: see how things are different"],
            ),
            (
                "A colleague asks you to sign something you have not read. What do you say?",
                ["Your name means that you checked it", "Ask for a few minutes to read it", "Stay friendly, but firm"],
                ["signature: your name, written by you", "responsible: able to be blamed or trusted", "firm: not changing your mind"],
            ),
            (
                "How do you explain numbers to people who do not like them?",
                ["Say what the number means for them", "Use one simple comparison", "Leave out what they do not need"],
                ["simplify: make easier", "comparison: saying how two things are alike", "main point: the most important idea"],
            ),
            (
                "Why should one person not both pay the bills and check them?",
                ["A second person can catch honest mistakes", "It makes cheating harder", "How a small shop with one worker could do it"],
                ["control: a step that prevents mistakes", "fraud: tricking people to get money", "separate: keep apart"],
            ),
            (
                "How would you help a small shop to spend less?",
                ["List everything it pays for", "Ask what customers would not miss", "What you would never cut"],
                ["reduce: make less", "essential: very important", "supplier: a business that sells to shops"],
            ),
            (
                "What do you do when you are not sure about a rule at work?",
                ["Look it up before you act", "Ask someone who knows, and note the answer", "Why guessing is risky"],
                ["guideline: advice about how to do something", "confirm: make sure", "risky: able to go wrong"],
            ),
            (
                "How do you stay careful when the work is boring?",
                ["Do it in short parts", "Take away what distracts you", "Reward yourself at the end"],
                ["concentrate: give all your attention", "routine: ordinary and repeated", "distract: take someone's attention away"],
            ),
        ],
        HARD: [
            (
                "Your manager asks you to hide a loss. What do you do?",
                ["Ask questions first, in case you misunderstood", "False accounts mislead people and can break the law", "If it goes on, tell someone senior or the auditor"],
                ["auditor: someone who checks the accounts", "ethical: morally right", "refuse: say that you will not do it"],
            ),
            (
                "Should every student learn about money at school?",
                ["Everyone will deal with savings, loans and tax", "It could protect people from scams and bad loans", "The school day is full, so it could be part of maths"],
                ["financial literacy: understanding money", "compulsory: something you must do", "practical: useful in real life"],
            ),
            (
                "Will software replace accountants?",
                ["Software is quick at entries and sums", "People are still needed for judgement and advice", "More of the work may become checking and explaining"],
                ["automate: make a machine do it", "judgement: deciding wisely", "adapt: change to fit something new"],
            ),
            (
                "Is it ever fine to round a number up in a report?",
                ["Round numbers are easier to read", "They can hide a problem", "How you would tell the reader"],
                ["approximately: about, not exactly", "accurate: without mistakes", "mislead: give a wrong idea"],
            ),
            (
                "Should a company show its workers how much money it makes?",
                ["People may feel trusted, and work with more care", "Some may worry or ask for more", "What you would share"],
                ["transparent: open, with nothing hidden", "profit: the money left after costs", "confidential: secret, not to be shared"],
            ),
            (
                "Is it better to save money or to spend it on experiences?",
                ["Savings protect you when life changes", "Memories can stay with you for years", "How you would divide a salary"],
                ["experience: something you live through", "security: feeling safe", "balance: the right amount of each"],
            ),
            (
                "You find that a friend at work is cheating. What do you do?",
                ["Make sure of the facts", "Think about who is being hurt", "Whom you would tell, and how"],
                ["loyalty: staying on someone's side", "report: tell someone in charge", "dilemma: a hard choice between two things"],
            ),
            (
                "Should rich people pay a larger share of their income in tax?",
                ["They can give more and still live well", "Some say that it takes away a reason to earn", "What the money should be used for"],
                ["income: the money you earn", "fair: right for everyone", "incentive: a reason to do something"],
            ),
            (
                "Is a cheap product always the cheaper choice?",
                ["It may break and need to be bought again", "Sometimes cheap is good enough", "Something you had to replace"],
                ["durable: lasting a long time", "replace: get a new one", "in the long run: after a long time"],
            ),
            (
                "Should a business grow fast or stay small and safe?",
                ["Growing fast may need borrowed money", "Staying small can mean missing a chance", "What you would do with your own shop"],
                ["expand: get bigger", "risk: a chance that something goes wrong", "steady: not changing much"],
            ),
            (
                "Is it wrong to follow a rule that you think is unfair?",
                ["Rules keep order, and people count on them", "A rule can be questioned in the right way", "An example from college or work"],
                ["obey: do what a rule says", "object: say that you do not agree", "ethical: morally right"],
            ),
            (
                "Do people work better for money or for praise?",
                ["Money pays for life", "Praise shows that someone noticed", "What has worked for you"],
                ["motivate: make someone want to do something", "recognition: showing that you value work", "reward: something you get for good work"],
            ),
            (
                "Should parents tell their children how much they earn?",
                ["Children learn what things cost", "They may worry, or tell others", "The right age to talk about it"],
                ["private: only for you", "honest: telling the truth", "appropriate: right for the moment"],
            ),
            (
                "Is it fair that some jobs pay far more than others?",
                ["Some need long training or carry great risk", "Some hard and useful jobs pay little", "What you would change"],
                ["salary: fixed pay every month", "value: what something is worth", "inequality: when things are not equal"],
            ),
            (
                "Would you take a lower salary for work that you love?",
                ["You spend many hours of your life at work", "Bills still have to be paid", "How much less you would accept"],
                ["passion: a strong love for something", "compromise: accept a little less", "satisfaction: feeling happy with what you do"],
            ),
        ],
    },
    "teacher": {
        EASY: [
            (
                "Describe a teacher you will never forget.",
                ["What they taught, and when", "One thing they said or did", "How it changed you"],
                ["encourage: give someone confidence", "strict: making sure that rules are followed", "influence: change how someone thinks"],
            ),
            (
                "What helps you to learn something new?",
                ["Practising a little on many days works better than one long day", "Testing yourself without looking at the book", "Explaining it to someone else"],
                ["revise: study again", "recall: bring back to mind", "concept: an idea"],
            ),
            (
                "What makes a class interesting?",
                ["Examples from real life", "Students talk and do things, and don't only listen", "The teacher enjoys the subject"],
                ["activity: something the class does", "participate: take part", "curious: wanting to know more"],
            ),
            (
                "Which lesson from school do you still remember?",
                ["What it was about", "What the teacher did", "Why it stayed with you"],
                ["lesson: a time when you are taught", "memorable: easy to remember", "inspire: give someone the wish to do something"],
            ),
            (
                "What was hard for you to learn as a child?",
                ["Why it was hard", "Who helped you", "How you feel about it now"],
                ["struggle: find something very hard", "give up: stop trying", "overcome: get past a problem"],
            ),
            (
                "What would your perfect classroom look like?",
                ["The seats, the walls and the light", "What students would do there", "What you would leave out"],
                ["comfortable: pleasant to be in", "colourful: full of colours", "space: room to move"],
            ),
            (
                "How would you teach someone to ride a bicycle?",
                ["Begin in a safe, open place", "Hold on, and then let go", "What to say when they fall"],
                ["balance: staying up without falling", "encourage: give someone confidence", "practise: do again and again"],
            ),
            (
                "Which age group would you like to teach, and why?",
                ["What they are like at that age", "What you could give them", "What would be hard"],
                ["age group: people of about the same age", "patient: able to wait calmly", "energetic: full of energy"],
            ),
            (
                "Tell us about something you taught to a friend or a cousin.",
                ["What it was", "How you showed it", "How you knew that they had learned it"],
                ["demonstrate: show how to do something", "explain: make clear", "proud: pleased with what someone did"],
            ),
            (
                "What did you enjoy most about school?",
                ["A subject, a friend or a place", "A day you remember", "What you miss now"],
                ["miss: feel sad that something is gone", "classmate: someone in your class", "childhood: the time when you were a child"],
            ),
            (
                "How do you study for an exam?",
                ["When and where you study", "What you do first", "What you would tell a younger student"],
                ["revise: study again", "timetable: a plan of times", "concentrate: give all your attention"],
            ),
            (
                "Which book would you read to a class?",
                ["What it is about", "Why children would like it", "What you would ask them afterwards"],
                ["character: a person in a story", "imagination: making pictures in your mind", "moral: what a story teaches"],
            ),
            (
                "What games help children to learn?",
                ["A game you played", "What it taught you", "How you would use it in class"],
                ["rules: what players must follow", "team: a group that plays together", "fun: something you enjoy"],
            ),
            (
                "What do you do when you cannot answer a question?",
                ["Say so, and find out together", "Where you would look", "Why it is fine not to know"],
                ["honest: telling the truth", "look up: search for", "curious: wanting to know more"],
            ),
            (
                "What small thing did a teacher do that made you happy?",
                ["What happened", "How you felt", "How it changed the way you worked"],
                ["praise: say that someone did well", "notice: see", "confidence: believing in yourself"],
            ),
        ],
        MEDIUM: [
            (
                "How would you help a student who is falling behind?",
                ["Find out what is difficult, in class or at home", "Go back to the last thing they understood", "Praise small steps, and check often"],
                ["fall behind: do worse than the others", "progress: getting better", "confidence: believing in yourself"],
            ),
            (
                "Explain to a child why we have day and night.",
                ["The Earth spins, and one turn takes about 24 hours", "The side that faces the Sun has day", "The other side has night at the same time"],
                ["spin: turn round and round", "face: point towards", "at the same time: together"],
            ),
            (
                "How would you handle a noisy class?",
                ["Wait quietly, or change the activity, without shouting", "Agree on a few clear rules with the class", "Find out if the work is too easy or too hard"],
                ["attention: listening and watching", "manage: keep under control", "rule: what people must or must not do"],
            ),
            (
                "How would you teach a class where some learn fast and some slowly?",
                ["Give the quick ones something deeper", "Let students help each other", "Check on the quiet ones"],
                ["level: how much someone knows", "pair: two people together", "pace: how fast you go"],
            ),
            (
                "A parent says that the marks you gave are unfair. What do you say?",
                ["Thank them for coming to you", "Show the work, and how you marked it", "Agree on what could help the child"],
                ["concern: a worry", "explain: make clear", "criteria: the points you judge by"],
            ),
            (
                "How would you help a shy student to speak?",
                ["Let them speak to one person first", "Give time to think before the answer", "Praise the try, and not only the answer"],
                ["shy: nervous with other people", "pressure: a strong push to do something", "gradually: little by little"],
            ),
            (
                "How do you make a dull subject interesting?",
                ["Connect it with their own lives", "Let them make or act something", "A teacher who did this well"],
                ["dull: not interesting", "relevant: connected to their lives", "activity: something the class does"],
            ),
            (
                "Your lesson is not working. What do you do?",
                ["Stop and ask what is not clear", "Try another example", "Note what to change for the next time"],
                ["adapt: change to fit something new", "flexible: easy to change", "reflect: think about what happened"],
            ),
            (
                "How do you know that students have really understood?",
                ["Ask them to explain it in their own words", "Give a new problem of the same kind", 'Why "Do you understand?" is not enough'],
                ["understand: know the meaning of", "apply: use in a new case", "check: make sure"],
            ),
            (
                "How would you plan a school trip?",
                ["What students should learn from it", "Safety, money and permission from parents", "What you would do after you come back"],
                ["permission: being allowed", "supervise: watch over", "safety: being out of danger"],
            ),
            (
                "Two students are fighting. What do you do?",
                ["Keep everyone safe first", "Listen to each of them alone", "Help them to talk when they are calm"],
                ["separate: keep apart", "calm down: become less angry", "solve: find an answer to"],
            ),
            (
                "How would you explain fractions with food?",
                ["Cut a roti or a pizza into equal parts", "Ask who gets more: a half or a quarter", "Let them cut and share it themselves"],
                ["fraction: a part of a whole", "equal: the same size", "quarter: one of four equal parts"],
            ),
            (
                "How would you use a phone to teach better?",
                ["Short videos, sound or pictures", "Students can record themselves", "When to put it away"],
                ["record: keep sound or pictures", "tool: something that helps you do a job", "limit: the most that is allowed"],
            ),
            (
                "A student never does the homework. What could be the reason?",
                ["They may not understand it", "There may be no quiet place or time at home", "How you would find out kindly"],
                ["homework: school work done at home", "reason: why something happens", "support: help someone"],
            ),
            (
                "How do you give a low mark without hurting a student?",
                ["Say what was good first, if it is true", "Show the one thing to work on next", "Tell them that you believe they can do it"],
                ["disappointed: sad about a result", "improve: get better", "constructive: meant to help"],
            ),
        ],
        HARD: [
            (
                "Should phones be allowed in class?",
                ["They can help with research and quick quizzes", "Messages and games distract people, and even having a phone nearby can", "They could be used only when the teacher asks"],
                ["distract: take someone's attention away", "ban: not allow", "research: looking for information"],
            ),
            (
                "Are exams a fair way to judge students?",
                ["Everyone gets the same questions and the same time", "Written exams can miss skills such as teamwork and speaking", "Projects and exams together can show more"],
                ["assess: judge how well someone is doing", "memorise: learn by heart", "fair: treating everyone equally"],
            ),
            (
                "Should teachers be paid by their students' results?",
                ["It rewards teachers who make an effort", "Results also depend on home, health and earlier schooling", "Teachers might teach only what is in the exam"],
                ["reward: something you get for good work", "factor: one of the things that affect a result", "outcome: the final result"],
            ),
            (
                "Should homework be banned for young children?",
                ["They need time to play and sleep", "A little practice can help them to remember", "What homework would be worth it"],
                ["ban: not allow", "burden: something hard to carry", "purpose: the reason for something"],
            ),
            (
                "Should students choose what they study?",
                ["People work harder on what they like", "They may miss something they need later", "At what age they should choose"],
                ["choice: being able to choose", "compulsory: something you must do", "explore: try and discover"],
            ),
            (
                "Is it better to be a strict teacher or a friendly one?",
                ["Clear rules help a class to feel safe", "Students ask more when they are not afraid", "How one person can be both"],
                ["strict: making sure that rules are followed", "respect: showing that someone matters", "approachable: easy to talk to"],
            ),
            (
                "Can AI replace a teacher?",
                ["It can answer at any hour and never gets tired", "It may not notice that a child is sad", "How the two could work together"],
                ["replace: take the place of", "personal: made for one person", "empathy: understanding how someone feels"],
            ),
            (
                "Should marks be shown to the whole class?",
                ["Some students work harder when others can see", "Others feel ashamed and give up", "What you would do instead"],
                ["ashamed: feeling bad about yourself", "compete: try to do better than others", "private: only for you"],
            ),
            (
                "Should schools teach life skills, such as cooking and money?",
                ["Everyone needs them as adults", "The school day is already full", "Which one you would add first"],
                ["life skill: something useful every day", "independent: able to do things alone", "curriculum: what a school teaches"],
            ),
            (
                "Do school uniforms make students more equal?",
                ["Clothes do not show who has more money", "Uniforms take away a way to show who you are", "What you felt about yours"],
                ["uniform: the same clothes for everyone", "equal: the same as others", "identity: who you are"],
            ),
            (
                "Is failing an exam always a bad thing?",
                ["It can show you what to work on", "It can hurt, and cost time", "A failure that taught you something"],
                ["failure: when something does not work", "resilience: staying strong after problems", "setback: a problem that slows you down"],
            ),
            (
                "Should children learn first in their own language?",
                ["New ideas are easier in words they know", "Other languages may help them later", "What it was like for you"],
                ["mother tongue: the first language you learned", "medium: the language used for teaching", "fluent: able to speak easily"],
            ),
            (
                "Should parents choose their child's career?",
                ["Parents know more about life", "The child has to live with the choice", "How they could decide together"],
                ["career: the work you do over many years", "pressure: a strong push to do something", "guidance: help with a decision"],
            ),
            (
                "Is group work fair to every student?",
                ["They learn to share and to listen", "One person may do most of the work", "How you would mark it"],
                ["share: divide between people", "effort: the work you put in", "contribute: do your part"],
            ),
            (
                "Should school start later in the morning?",
                ["Many young people find it hard to wake up early", "Parents and buses have their own times", "What time you would choose"],
                ["schedule: a plan of times", "alert: awake and thinking clearly", "convenient: easy for people"],
            ),
        ],
    },
}
