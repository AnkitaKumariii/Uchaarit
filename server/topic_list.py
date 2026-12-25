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
                ["Call the bank at once, to block the card or account", "Report it on 1930, the cyber crime helpline, and at cybercrime.gov.in", "Remember that real bank staff never ask for an OTP"],
                ["OTP: a password that works only once", "block: stop it from being used", "scam: a dishonest trick to get money"],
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
        ],
    },
}
