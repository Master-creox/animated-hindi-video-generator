# Caption and pin comment

Short beats long. The video carries the story; the caption carries the
hook, one lesson, and the reporting route.

## Caption shape

```
<Hook: the loss in one line.> <How the trick works, one line.>
<The one action that prevents it.> Paisa gaya ho to 1930, cybercrime.gov.in.
#TopicTag #CyberSafety
```

- 2–4 short sentences. No paragraph walls.
- 2–3 hashtags maximum, topic first.
- Reporting route in every scam caption: 1930 + cybercrime.gov.in.
- No engagement bait ("comment YES for free..."), no fake promises.

## Pin comment shape

```
3 niyam: 1. <rule>. 2. <rule>. 3. <rule>. Paisa gaya to 1930 / cybercrime.gov.in.
```

- The same three rules as the video, worded as actions.
- One line if possible; it must be readable without expanding.

## Generate both

```bash
python3 scripts/make_caption.py --topic "Fake Hotel Booking" \
  --hook "New Year hotel aadhe daam me mila, advance gaya, hotel hai hi nahi." \
  --lesson "Thag asli hotel ki nakli website par search ad chalata hai." \
  --action "Official app se book karo, personal UPI par advance kabhi mat do." \
  --rule "Ad wale link se nahi, official app/website se book karo" \
  --rule "Advance personal UPI par kabhi mat bhejo" \
  --rule "Hadd se sasta daam + jaldi ka pressure = khatra" \
  --hashtag FakeHotelBooking --hashtag NewYearScam --hashtag CyberSafety
```
