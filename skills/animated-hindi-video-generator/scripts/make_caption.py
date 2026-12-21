#!/usr/bin/env python3
"""Build a short caption + 3-point pin comment for an animated short video.

Works for any topic. Use --category scam for fraud/safety videos (adds
the 1930 reporting line); --category general (default) for story,
study, festival, motivation, news, history, science, comedy, etc.

Standard library only. Examples:
    python3 make_caption.py --category general \
        --topic "Subah 4 Baje Uthna" \
        --hook "Topper ka secret alarm nahi, routine hai." \
        --rule "Sone ka time fix karo" \
        --rule "Phone bed se door rakho" \
        --rule "Uthte hi paani aur roshni" \
        --hashtag Motivation --hashtag StudentLife

    python3 make_caption.py --category scam \
        --topic "Fake Hotel Booking" \
        --hook "Advance gaya, hotel hai hi nahi." \
        --rule "Official app se book karo" \
        --rule "Advance personal UPI par mat bhejo" \
        --rule "Sasta daam + jaldi ka pressure = khatra" \
        --hashtag FakeHotelBooking --hashtag CyberSafety
"""
import argparse
import sys

REPORT_LINE = "Paisa gaya ho to 1930, cybercrime.gov.in."
PIN_REPORT = "Paisa gaya to 1930 / cybercrime.gov.in."


def sentence(text: str) -> str:
    text = text.strip()
    if text and text[-1] not in ".!?":
        text += "."
    return text


def build_caption(args: argparse.Namespace) -> str:
    parts = [sentence(args.hook)]
    if args.lesson:
        parts.append(sentence(args.lesson))
    if args.action:
        parts.append(sentence(args.action))
    if args.law:
        parts.append(sentence(args.law))
    if args.category == "scam":
        parts.append(REPORT_LINE)
    caption = " ".join(parts)
    tags = []
    for tag in args.hashtag or []:
        tag = tag.lstrip("#").replace(" ", "")
        if tag:
            tags.append("#" + tag)
    if tags:
        caption += " " + " ".join(tags)
    return caption


def build_pin(args: argparse.Namespace) -> str:
    numbered = " ".join(
        f"{i}. {sentence(rule)}" for i, rule in enumerate(args.rule, 1)
    )
    label = "niyam" if args.category == "scam" else "baatein"
    pin = f"{len(args.rule)} {label}: {numbered}"
    if args.category == "scam":
        pin += f" {PIN_REPORT}"
    return pin


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--category", choices=["general", "scam"],
                        default="general",
                        help="scam adds the 1930 reporting line; "
                             "general (default) is for all other topics")
    parser.add_argument("--topic", required=True,
                        help="Video topic, e.g. 'Subah 4 Baje Uthna'")
    parser.add_argument("--hook", required=True,
                        help="One-line hook: question/moment/loss first")
    parser.add_argument("--lesson", default="",
                        help="Core idea / how it works, one line")
    parser.add_argument("--action", default="",
                        help="The one action or takeaway")
    parser.add_argument("--law", default="",
                        help="Optional law line (legal/scam topics), "
                             "e.g. 'BNS 318(4): 7 saal tak jail'")
    parser.add_argument("--rule", action="append", required=True,
                        help="One takeaway for the pin comment; repeat "
                             "for each point (3 recommended)")
    parser.add_argument("--hashtag", action="append", default=[],
                        help="Hashtag without '#'; repeat up to 3 times")
    args = parser.parse_args()

    if len(args.rule) != 3:
        print(f"warning: {len(args.rule)} points given; the format is "
              f"built for 3", file=sys.stderr)

    print(f"Topic: {args.topic}")
    print(f"Caption: {build_caption(args)}")
    print(f"Pin: {build_pin(args)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
