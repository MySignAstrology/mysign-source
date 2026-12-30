"""
The line of the day, v4 copy arm: the short ones.

What engine/lines.py falls back to when engine/todaycard.py has no model or its
drafts all fail. Same tables, picked the same way, as engine/lines_v3.py. The
line is the whole notification, so it is written to be repeated to a friend.

Rules every line keeps (pinned in tests/test_lines_v4.py):
- 60 characters at most, one sentence or two very short ones.
- One of: a call-out, permission, a dare, a compliment, or something strange.
  Never a chore, and nothing about phones, inboxes or to-do lists.
- It says the thing and stops. The reason is a tap away, never in the line.
- True to the natal point and the tone: flow = it comes easily, tense = it
  rubs, fuse = it is loud.
- An exact thing they do beats a slogan. "It" and "they" are clear on their own.
- Still fine to read on the worst day of someone's year, and with a partner who
  isn't safe: never "give in", "say yes" or "let it be over".
- Never about looks, worth, money, health or being unloved; never a warning, a
  prediction or a question; no planet or sign names; nobody has a gender.
"""

FLOW, TENSE, FUSE = "flow", "tense", "fuse"

LINES = {
    # Love, taste, being wanted.
    "Venus": {
        FLOW:  ["Let them like you. You’ve made it hard enough.",
                "People copy your taste and think you haven’t noticed.",
                "Flirt badly. It’s working anyway.",
                "You’re allowed to be someone’s favorite."],
        TENSE: ["You like them more than your voice is letting on.",
                "Stop auditioning for people you don’t even like.",
                "You dropped a hint so subtle that only you heard it.",
                "You’ve planned the whole romance. They don’t know yet."],
        FUSE:  ["Tell them you like them before you make it a joke.",
                "You’re not subtle. Everyone knows. Carry on.",
                "Be too much. The right ones lean in.",
                "Someone is about to get your full attention. Brave of them."],
    },
    # Feelings, home, needs.
    "Moon": {
        FLOW:  ["Go home early. Explain nothing.",
                "You’re the reason the room feels safe.",
                "You give better hugs than you admit to wanting.",
                "You’ve been easy to love lately. Let it be easy."],
        TENSE: ["You said it’s fine in the voice that means it isn’t.",
                "Cancel. They were hoping you would.",
                "You’re keeping score and calling it patience.",
                "You can be upset without building a case first."],
        FUSE:  ["Feel it all the way through. Then have dinner.",
                "You think you hid that reaction. You did not.",
                "You could cry at a commercial today. Allow it.",
                "You feel things at full volume in a very quiet voice."],
    },
    # Who you are, being seen.
    "Sun": {
        FLOW:  ["Take the compliment. Don’t hand it back.",
                "You’re the one people save the good story for.",
                "Be seen enjoying yourself.",
                "An older you would be showing you off right now."],
        TENSE: ["You apologized to someone who stepped on your foot.",
                "You already know who you are. You’re being polite about it.",
                "Stop explaining yourself to the back row.",
                "Being agreeable isn’t your real personality."],
        FUSE:  ["Go first. They’re all waiting for someone to.",
                "Tell them what you’re proud of. No disclaimer.",
                "You’re allowed one shameless brag before dinner.",
                "You tell a story better than it happened. Continue."],
    },
    # What you say, how you decide.
    "Mercury": {
        FLOW:  ["Say the first version. The nice one is worse.",
                "You’re funnier than you’re letting them know.",
                "Change your mind and don’t apologize.",
                "Tell the story. Exaggerate the ending."],
        TENSE: ["You’ve asked four people. You liked the second answer.",
                "You’ve won this argument alone eleven times.",
                "You asked for advice. You wanted applause.",
                "Say less. It frightens them."],
        FUSE:  ["You’re right. Be charming about it.",
                "Say the thing everyone is standing around.",
                "You start sentences with no idea how they end. It works.",
                "One honest sentence. Then leave the room."],
    },
    # Drive, anger, desire.
    "Mars": {
        FLOW:  ["Make the first move. Waiting is just hoping.",
                "You’ve researched it so long you could teach it.",
                "You were going to quit until someone agreed with you.",
                "Want it like you’re not embarrassed."],
        TENSE: ["You’re angry at the wrong person, and you know it.",
                "You’re still arguing with someone who went home.",
                "You said no problem like it was a legal threat.",
                "You’re right, and it’s ruining a perfectly good dinner."],
        FUSE:  ["You’re one small inconvenience from a speech.",
                "You press the elevator button twice, as if it helps.",
                "Ask for exactly what you want. Then stop talking.",
                "You added one more thing. You always add one more."],
    },
    # Appetite, luck, more.
    "Jupiter": {
        FLOW:  ["Ask for more. The polite amount was boring.",
                "You came for ten minutes and ended up hosting.",
                "Order for the person you’re becoming.",
                "You overshared in the first five minutes. They loved it."],
        TENSE: ["You promised three people the same evening.",
                "You’ve started five things. The first one misses you.",
                "You don’t want all of it. You want to be asked.",
                "Finish one thing before you fall for another."],
        FUSE:  ["Think bigger, then embarrass yourself slightly.",
                "You can’t host three people without making a menu.",
                "You said just a quick hello forty minutes ago.",
                "Be a story someone else tells later."],
    },
    # Rules, time, pressure.
    "Saturn": {
        FLOW:  ["You did the hard part. Nobody clapped. I saw.",
                "You can say no without a presentation.",
                "You’re becoming someone you’d have looked up to.",
                "Keep the promise nobody knows you made."],
        TENSE: ["You set a deadline nobody asked for and you’re losing.",
                "You can put it down. It isn’t even yours.",
                "You reread your own message to see how it sounded.",
                "You’re strict with yourself in someone else’s voice."],
        FUSE:  ["You’re the friend with the spare key. Of course you are.",
                "Be the grown-up, then be impossible about it later.",
                "Quit the thing you only keep out of guilt.",
                "Take yourself seriously. It suits you."],
    },
    # How you come across.
    "Ascendant": {
        FLOW:  ["Walk in like it was your idea.",
                "People relax when you arrive. Notice it.",
                "You just walked in and the conversation got better.",
                "Strangers in line tell you their whole life story."],
        TENSE: ["They think you’re cold. You’re counting exits.",
                "You’ve rehearsed hello. It was already good.",
                "You look relaxed. It took all morning.",
                "You’re performing chill and everyone can tell."],
        FUSE:  ["Overdressed is a point of view.",
                "They noticed. Pretend you didn’t.",
                "You wore that on purpose. It worked.",
                "You’re the one they describe on the way home."],
    },
    # Work, reputation.
    "Midheaven": {
        FLOW:  ["Say you did it. Use the word I.",
                "You make the hard part look easy, then call it luck.",
                "You make it look easy. Tell them it wasn’t.",
                "Let them be impressed. Don’t ruin it."],
        TENSE: ["You want the credit. Stop being cute about it.",
                "You outgrew this a while ago. You’re just loyal.",
                "You fixed it, then said it was nothing. It was not nothing.",
                "Stop rescuing people who are on a salary."],
        FUSE:  ["You’ve been running this place without the title.",
                "You did the work and thanked everyone else for it.",
                "You described your huge plan as a little idea again.",
                "Aim at the thing you’d deny wanting."],
    },
    # The old hurt, and what you learned from it.
    "Chiron": {
        FLOW:  ["It doesn’t sting anymore. You can stop checking.",
                "You turned out kinder than what happened.",
                "You told that story without wincing. Progress.",
                "You give the advice you once needed. It’s very good."],
        TENSE: ["That’s an old bruise. They only brushed it.",
                "Nobody is grading you. Unclench.",
                "You flinched. They were being nice.",
                "Stop rehearsing for a fight from years ago."],
        FUSE:  ["What they teased you for is your best feature.",
                "You still remember what they said. They were wrong.",
                "You’re tender about it because it mattered.",
                "You had every reason to turn bitter. You got funny."],
    },
}

# Natal points without their own table (the outer planets, the Node...).
OTHER = {
    FLOW:  ["Your weirdest idea this week is also your best.",
            "You still order the thing you stopped liking in spring.",
            "You’re about to become insufferable about a new hobby.",
            "You like something you made fun of last year."],
    TENSE: ["You’re missing a version of it that never existed.",
            "You’re loyal to a plan you don’t even like.",
            "You want change, as long as nothing moves.",
            "You keep redecorating a decision you haven’t made."],
    FUSE:  ["You’ve said one day so often it should have a date.",
            "You’ve changed your mind about olives, and about people.",
            "Surprise the person who thinks they know you.",
            "You’re halfway through a change nobody has noticed yet."],
}

# Quiet days: the Moon's sign carries the line. Keyed by sign; never named.
MOON = {
    "Aries":       ["You’re bored for four minutes and now there’s a project.",
                    "You’re bored. That’s how it always begins.",
                    "Be impatient for something good."],
    "Taurus":      ["Refuse to be rushed. Enjoy how it annoys them.",
                    "Have the nice one. This is the occasion.",
                    "You’re stubborn and correct. Lovely combination."],
    "Gemini":      ["You’ve told that story three ways. All of them happened.",
                    "Gossip, but only about yourself.",
                    "You contain a whole dinner party."],
    "Cancer":      ["Stay in. Be missed.",
                    "You remember everything. Mention one nice thing.",
                    "Let someone else ask if you’ve eaten."],
    "Leo":         ["Make an entrance. A small one counts.",
                    "You’re a lot of fun when nobody’s filming.",
                    "Ask to be adored. Be specific."],
    "Virgo":       ["Leave it slightly wrong. See who survives.",
                    "You noticed. You always notice. Say one thing.",
                    "You found the one mistake. You were delighted."],
    "Libra":       ["Pick one. Don’t ask the table.",
                    "You made everyone comfortable and sat on the bad chair.",
                    "Be less fair and more honest."],
    "Scorpio":     ["Keep one secret. Just for the glow.",
                    "Ask the question that changes the evening.",
                    "You worked it out days ago. You’re enjoying the show."],
    "Sagittarius": ["You’re mentally packed for a trip nobody has booked.",
                    "Say it too honestly, then laugh first.",
                    "You said you’d leave early and then took your shoes off."],
    "Capricorn":   ["Stop at good. Go outside.",
                    "You’ve been responsible since you were nine.",
                    "You planned the fun so well it has a second location."],
    "Aquarius":    ["You told someone new the weird fact. They loved it.",
                    "You want closeness and an exit. Fair.",
                    "You changed your mind and now you’re its biggest fan."],
    "Pisces":      ["Believe one thing you can’t prove.",
                    "That feeling might belong to someone else. Return it.",
                    "You missed half of that. You were somewhere nicer."],
}

QUIET = ["Nothing is asking for you today. Enjoy the rudeness of it.",
         "The sky is off duty. So are you.",
         "Quiet sky. You’re unsupervised.",
         "Nobody is steering. Take the wheel or a nap.",
         "A day with no plot. You were due one."]

# Any strong day, whatever it touches, once the ones above have been seen.
GENERAL = {
    FLOW:  ["It’s allowed to be this easy.",
            "Someone praised you and you looked behind you.",
            "Someone is quietly glad you exist. Act natural.",
            "Someone is copying how you say things.",
            "Leave while you’re still having fun.",
            "You were right to want that.",
            "Let it go well without checking it for traps.",
            "You’re having a nice time and it’s making you suspicious.",
            "Pretend you’ve done this before. You sort of have.",
            "Be nicer to the person you were last year."],
    TENSE: ["You don’t have to win this one.",
            "You’re one honest sentence from a nap.",
            "Let it be awkward. You’ve survived worse dinners.",
            "You’re being very mature and hating every minute.",
            "Do nothing, dramatically.",
            "Stop being understanding for one afternoon.",
            "You made it a rule. You can unmake it.",
            "You’ve explained enough. They have what they need.",
            "You’re tired of being the easy one.",
            "Disappoint someone gently."],
    FUSE:  ["You said trust me with nothing to back it up. It worked.",
            "You’re a bit much today and it’s going very well.",
            "You turned the music up to finish one more song.",
            "You’re not too intense. They’re underdressed.",
            "Somebody is going to quote you tomorrow.",
            "You have main-stage opinions about very small things.",
            "You’ve got the look of someone with a plan and no map.",
            "You laugh too loudly at your own jokes. Keep it.",
            "You laughed before you got to the funny part.",
            "Turn it up until it’s funny."],
}
