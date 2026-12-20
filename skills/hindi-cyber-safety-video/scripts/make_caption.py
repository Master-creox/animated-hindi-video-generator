#!/usr/bin/env python3
"""Build a short caption + 3-rule pin comment for a Hindi safety video.

Standard library only. Example:
    python3 make_caption.py --topic "Fake Hotel Booking" \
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


def build_pin(rules: list[str]) -> str:
    numbered = " ".join(f"{i}. {sentence(rule)}" for i, rule in enumerate(rules, 1))
    return f"{len(rules)} niyam: {numbered} {PIN_REPORT}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", required=True, help="Video topic, e.g. 'Fake Hotel Booking'")
    parser.add_argument("--hook", required=True, help="One-line hook: the loss first")
    parser.add_argument("--lesson", default="", help="How the trick works, one line")
    parser.add_argument("--action", default="", help="The one action that prevents it")
    parser.add_argument("--law", default="", help="Optional law line, e.g. 'BNS 318(4): 7 saal tak jail'")
    parser.add_argument("--rule", action="append", required=True,
                        help="One rule for the pin comment; repeat for each rule (3 recommended)")
    parser.add_argument("--hashtag", action="append", default=[],
                        help="Hashtag without '#'; repeat up to 3 times")
    args = parser.parse_args()

    if len(args.rule) != 3:
        print(f"warning: {len(args.rule)} rules given; the format is built for 3",
              file=sys.stderr)

    caption = build_caption(args)
    if args.law:
        caption = caption.replace(REPORT_LINE, f"{sentence(args.law)} {REPORT_LINE}")
    pin = build_pin(args.rule)

    print(f"Topic: {args.topic}")
    print(f"Caption: {caption}")
    print(f"Pin: {pin}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
