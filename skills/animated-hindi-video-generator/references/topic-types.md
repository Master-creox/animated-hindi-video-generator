# Topic types — script structure per category

Every category uses the same production loop (moving animated clips,
voice, caption + pin). Only the script spine changes. Common rules for
all: hook in the first 3 seconds, one scene per sentence, 45–65s,
three numbered takeaways near the end, one spoken close line.

## Story
Hook: a moment mid-action ("Train chhootne wali thi, aur ticket
ghar par tha."). Beats: character + want → obstacle → attempt →
twist → resolution. Takeaways: the lesson, as 3 short lines.
Characters: define each story character in `character-sheet.md`
format before generating scenes; the host narrates or appears briefly.

## Study / education
Hook: the exam question or common confusion ("Photosynthesis me
plant khana banata hai, par kaise?"). Beats: question → mechanism in
plain words → one everyday example → common mistake → recap.
Takeaways: 3 points to remember for the exam. Boards/formulas as
clean stills (hybrid), never generated text.

## Festival
Hook: the festival scene itself (diyas, colours, sweets). Beats:
what we do today → origin story → meaning behind the ritual →
how to celebrate well/safely. Takeaways: 3 wishes or do's.
Verify origin stories; label legend as legend ("katha hai ki..."),
never present it as documented history.

## Motivation
Hook: the low point, honestly ("Result me fail. Ghar par sab chup.").
Beats: low point → small daily change → struggle → visible turn.
Takeaways: 3 habits the viewer can start today. No fake success
claims, no guaranteed-result promises; illustrative stories read as
stories.

## News explainer
Hook: the headline in one line. Beats: what happened/changed →
who is affected → what it means for the viewer → what to do next.
Takeaways: 3 actions or dates. Date every claim ("20 December se
..."), verify against the official source, and say what is still
unconfirmed. No rumour as news.

## History
Hook: the date + stakes ("16 December 1971. Sirf 13 din."). Beats:
situation → key events in order → outcome → why it still matters.
Takeaways: 3 facts to remember. Verify dates/names/numbers; round
numbers honestly ("lagbhag 93,000").

## Science
Hook: wonder ("Aasmaan neela kyun hai, safed kyun nahi?"). Beats:
question → mechanism step by step → everyday example → where you
see it daily. Takeaways: 3 one-line facts. Simplify, never falsify;
if the full answer needs a caveat, say "seedhi bhasha me...".

## Comedy
Hook: the relatable setup ("Hostel me Maggi banani thi, kettle
gayab."). Beats: setup → escalation x2 → punchline → tag line.
Takeaways can be 3 funny "rules" instead of lessons. Punch at
situations, never at a real person, community, or victim.

## Cyber-safety / scam awareness
Hook: the loss, first line ("Advance gaya, hotel hai hi nahi.").
Beats: how the scam unfolded → how the trick worked → law in one
simple line (optional law module: `laws-india.md`) → 3 rules →
reporting line 1930 / cybercrime.gov.in → close. This is the only
category that carries the law beat and reporting line by default.
Awareness only — never usable instructions to commit fraud.

## Picking a category
- User names a subject but no category → infer from intent
  (teach = study, celebrate = festival, warn = cyber-safety,
  entertain = story/comedy) and state the pick in one line.
- Mixed topics (festival + scam warning) → lead with the main
  category, borrow one beat from the other; the 1930 line appears
  only if a scam is actually described.
- Language follows the user: Hindi/Hinglish default, English on
  request; structures above work unchanged in either.
