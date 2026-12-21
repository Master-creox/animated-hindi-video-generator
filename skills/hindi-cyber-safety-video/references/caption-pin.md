# Caption and pin comment

Short beats long. The video carries the story; the caption carries the
hook, one lesson, and one action.

## Caption shape — general topics

```
<Hook: the question/moment in one line.> <The core idea, one line.>
<The one action or takeaway.>
#TopicTag #CategoryTag
```

## Caption shape — scam/safety topics only

```
<Hook: the loss in one line.> <How the trick works, one line.>
<The one action that prevents it.> Paisa gaya ho to 1930, cybercrime.gov.in.
#TopicTag #CyberSafety
```

- 2–4 short sentences. No paragraph walls.
- 2–3 hashtags maximum, topic first.
- Reporting route (1930 + cybercrime.gov.in) **only** when the video
  describes a scam/fraud. Motivation, study, festival, story, science
  and other general captions never carry it.
- No engagement bait ("comment YES for free..."), no fake promises.

## Pin comment shape

General:
```
3 baatein: 1. <takeaway>. 2. <takeaway>. 3. <takeaway>.
```

Scam/safety:
```
3 niyam: 1. <rule>. 2. <rule>. 3. <rule>. Paisa gaya to 1930 / cybercrime.gov.in.
```

- The same three takeaways as the video, worded as actions.
- One line if possible; it must be readable without expanding.

## Generate both

```bash
# General topic:
python3 scripts/make_caption.py --category general \
  --topic "Subah 4 Baje Uthna" \
  --hook "Topper ka secret alarm nahi, routine hai." \
  --lesson "Roz ek hi time par uthne se dimaag khud fresh rehta hai." \
  --action "Kal se sirf 30 minute pehle utho, phone door rakho." \
  --rule "Sone ka time fix karo" \
  --rule "Phone bed se door rakho" \
  --rule "Uthte hi paani aur roshni" \
  --hashtag Motivation --hashtag StudentLife

# Scam topic:
python3 scripts/make_caption.py --category scam \
  --topic "Fake Hotel Booking" \
  --hook "New Year hotel aadhe daam me mila, advance gaya, hotel hai hi nahi." \
  --lesson "Thag asli hotel ki nakli website par search ad chalata hai." \
  --action "Official app se book karo, personal UPI par advance kabhi mat do." \
  --rule "Ad wale link se nahi, official app/website se book karo" \
  --rule "Advance personal UPI par kabhi mat bhejo" \
  --rule "Hadd se sasta daam + jaldi ka pressure = khatra" \
  --hashtag FakeHotelBooking --hashtag NewYearScam --hashtag CyberSafety
```

## First comment shape

One genuine question viewers can answer from their own experience,
plus a soft support line. No engagement bait, no begging, no fake
promises.

```
<Question about viewer's experience?> Comment me batao.
Like, Comment and Support karna mat bhoolna.
```

Scam topics may add the reporting route once more; general topics
never carry 1930.
