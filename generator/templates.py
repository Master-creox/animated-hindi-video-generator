"""Offline script templates per field.

Used when no brain API key is configured. Templates give a complete
8-beat structure (hook -> problem -> 3 points -> example -> lesson ->
call to action) with the topic woven in, so the offline demo is a real
video, clearly labelled as a template script.
"""
from __future__ import annotations

FIELDS = [
    "motivation", "study", "science", "history", "festival", "comedy",
    "cyber-safety", "programming", "ai-ml", "news", "business",
    "health", "sports", "story", "general",
]

# field -> (hook, problem, point1, point2, point3, example, lesson)
_T = {
    "motivation": (
        "{topic} — mushkil lagta hai, lekin secret chhota hai.",
        "Roz ka plan banta hai, aur roz toot jata hai. Galti aapki nahi, tareeke ki hai.",
        "Pehla niyam: bada target nahi, sirf aaj ka chhota kadam rakho.",
        "Dusra niyam: mahaul badlo, phone aur dhyaan bhatkane wali cheezein door rakho.",
        "Teesra niyam: roz ek hi time par karo, aadat time se banti hai, josh se nahi.",
        "Sirf saat din aisa karke dekho, farak khud dikhne lagega.",
        "Jeet unki hoti hai jo roz thoda karte hain, kabhi rukte nahi.",
    ),
    "study": (
        "{topic} — exam me ye sawal pakka kaam aayega.",
        "Zyada tar students yahin atak jate hain, kyunki basics clear nahi hote.",
        "Pehla point: paribhasha ko apne shabdon me samjho, ratta mat maro.",
        "Dusra point: ek chhota example lo aur khud solve karke dekho.",
        "Teesra point: galti wali jagah note karo, wahi exam me number dilati hai.",
        "Roz sirf bees minute revision, aur ye topic pakka ho jayega.",
        "Samajh kar padho, number khud aayenge.",
    ),
    "science": (
        "{topic} — jawab aapke aas paas hi chhupa hai.",
        "Hum roz ye dekhte hain, lekin sochte nahi ki aisa hota kyun hai.",
        "Pehli baat: iske peeche ek simple sa niyam kaam karta hai.",
        "Dusri baat: chhoti chhoti cheezein milkar bada asar banati hain.",
        "Teesri baat: yahi niyam dusri jagah bhi dikhai deta hai.",
        "Ghar par chhota sa prayog karke khud dekh sakte ho.",
        "Sawal poochna hi science ki shuruaat hai.",
    ),
    "cyber-safety": (
        "{topic} — ek galat click, aur paisa gaya.",
        "Thag asli website jaisi nakli website banakar link bhejta hai.",
        "Pehla niyam: ad wale link se nahi, official app ya website se kaam karo.",
        "Dusra niyam: OTP, PIN aur password kisi ko kabhi mat batao.",
        "Teesra niyam: hadd se sasta daam aur jaldi ka pressure matlab khatra.",
        "Paisa gaya ho to turant 1930 par call karo aur cybercrime.gov.in par report karo.",
        "Thag jaldi karwata hai, aap ruk kar socho — yahi bachat hai.",
    ),
    "general": (
        "{topic} — aaj isey asaan shabdon me samjhte hain.",
        "Zyada tar log yahin confuse ho jate hain.",
        "Pehli baat dhyaan se suno, yahi sabse zaroori hai.",
        "Dusri baat ek example se bilkul saaf ho jayegi.",
        "Teesri baat roz ki zindagi me kaam aayegi.",
        "Chhota sa kadam aaj se shuru karo.",
        "Seekhna kabhi band mat karo, yahi aage badhne ka raasta hai.",
    ),
}

_OVERLAYS = ["Dhyaan Do!", "Problem Kya Hai?", "Pehla Niyam", "Dusra Niyam",
             "Teesra Niyam", "Example Dekho", "Asli Baat", "Follow Karo"]


def make_beats(topic: str, field: str = "general") -> list[dict]:
    """Return 8 beats: {overlay, narration, scene}."""
    t = _T.get(field, _T["general"])
    lines = [s.format(topic=topic) for s in t]
    lines.append("Aisi aur videos ke liye follow kar lo.")
    scenes = ["sunrise", "problem", "point", "point", "point",
              "example", "lesson", "end"]
    return [
        {"overlay": o, "narration": n, "scene": s}
        for o, n, s in zip(_OVERLAYS, lines, scenes)
    ]


def caption_and_pin(topic: str, field: str, beats: list[dict]) -> tuple[str, str]:
    points = [b["narration"] for b in beats[2:5]]
    tag = "#" + "".join(w.capitalize() for w in field.replace("-", " ").split())
    caption = (
        f"{topic} — {beats[0]['narration']} {beats[6]['narration']} "
        f"{tag} #HindiVideo #AnimatedVideo"
    )
    pin_lines = [f"{i}. {p}" for i, p in enumerate(points, 1)]
    pin = "3 baatein:\n" + "\n".join(pin_lines)
    if field == "cyber-safety":
        pin += "\nPaisa gaya ho to 1930 / cybercrime.gov.in par report karo."
    return caption, pin


def roleplay_beats(topic: str = "Fake Bank Call") -> list[dict]:
    """Dialogue roleplay: scam caller (villain) vs host, guest reacts."""
    lines = [
        ("host", "Dhyaan Do!", "Hi, main Aakash, aapka dost. Aaj ek asli jaisi fake call suno."),
        ("villain", "Fake Call Aayi", "Main bank se bol raha hun. Aapka account band hone wala hai!"),
        ("guest", "Ghabrahat", "Arre, account band? Ab kya karun, jaldi batao!"),
        ("villain", "OTP Maanga", "Bas apne phone par aaya OTP bata do, account bach jayega."),
        ("host", "Ruko!", "Ruko! Yahi thag ki chaal hai — jaldi aur darr."),
        ("host", "Pehla Niyam", "Bank kabhi OTP, PIN ya password phone par nahi maangta."),
        ("guest", "Samajh Gaya", "Matlab call kaat kar khud bank ki asli app kholun?"),
        ("host", "Follow Karo", "Bilkul. Aisi aur videos ke liye follow kar lo."),
    ]
    scenes = ["sunrise", "problem", "point", "point", "point",
              "example", "lesson", "end"]
    return [{"overlay": o, "narration": n, "speaker": s, "scene": sc}
            for (s, o, n), sc in zip(lines, scenes)]
