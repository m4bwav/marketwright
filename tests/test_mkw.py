"""Tests for mkw.py. Run from the repository root: python -m unittest discover -s tests"""
import contextlib
import io
import json
import re
import struct
import sys
import tempfile
import time
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "marketwright" / "scripts"))
import mkw  # noqa: E402


def png(path, w, h):
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    chunk = b"IHDR" + ihdr
    data = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + chunk + struct.pack(">I", zlib.crc32(chunk))
    Path(path).write_bytes(data)


def jpeg(path, w, h):
    sof = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, h, w, 1) + b"\x01\x11\x00"
    Path(path).write_bytes(b"\xff\xd8" + b"\xff\xe0" + struct.pack(">H", 4) + b"\x00\x00" + sof + b"\xff\xd9")


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = mkw.main(argv)
    return code, out.getvalue()


class EveryCommandHasAHelpLine(unittest.TestCase):
    def test_help_explains_each_command(self):
        import re
        import subprocess
        for group in ([], None):
            if group is None:
                continue
            r = subprocess.run([sys.executable, "-X", "utf8", mkw.__file__, *group, "--help"], capture_output=True, text=True, encoding="utf-8")
            part = r.stdout.split("positional arguments:", 1)[1]
            names = re.sub(r"\s", "", re.search(r"\{([^}]*)\}", part).group(1)).split(",")
            self.assertGreater(len(names), 2)
            for name in names:
                self.assertRegex(part, r"(?m)^    %s(?: \([^)]*\))?(?:  +\S| *\n {10,}\S)" % re.escape(name), name)


class Assets(unittest.TestCase):
    def test_sizes_from_headers(self):
        with tempfile.TemporaryDirectory() as t:
            png(Path(t, "a.png"), 920, 430)
            jpeg(Path(t, "b.jpg"), 1232, 706)
            self.assertEqual(mkw.image_size(Path(t, "a.png")), (920, 430))
            self.assertEqual(mkw.image_size(Path(t, "b.jpg")), (1232, 706))

    def test_complete_set_passes(self):
        with tempfile.TemporaryDirectory() as t:
            for i, (_, w, h, req) in enumerate(mkw.ASSETS):
                if req:
                    png(Path(t, "%d.png" % i), w, h)
            for i in range(5):
                png(Path(t, "shot%d.png" % i), 1920, 1080)
            code, out = run(["assets", t])
            self.assertEqual(code, 0, out)

    def test_missing_and_odd_sizes(self):
        with tempfile.TemporaryDirectory() as t:
            png(Path(t, "header.png"), 460, 215)  # the pre-2024 size Valve no longer accepts
            code, out = run(["assets", t])
            self.assertEqual(code, 1)
            self.assertIn("MISS header capsule", out)
            self.assertIn("header.png: 460x215 matches no Steam size", out)


class Timeline(unittest.TestCase):
    def test_business_days(self):
        # Friday 2027-09-17 minus 7 business days is Wednesday 2027-09-08
        self.assertEqual(mkw.business_days_before(mkw.d("2027-09-17"), 7).isoformat(), "2027-09-08")

    def test_picks_last_fest_before_release(self):
        code, out = run(["timeline", "--release", "2027-09-14"])
        self.assertIn("2027-06-14  Next Fest starts", out)
        self.assertIn("2027-05-10  Next Fest: demo submitted", out)  # 5 weeks before
        # Next Fest needs a public page, so the page deadline moves to the demo review, not two weeks before release
        self.assertIn("2027-05-10  latest day the Coming Soon page can go live: Next Fest", out)
        self.assertNotIn("2027-08-31", out)

    def test_no_fest_uses_two_week_rule(self):
        code, out = run(["timeline", "--release", "2027-01-20"])
        self.assertIn("2027-01-06  latest day the Coming Soon page can go live (two weeks", out)

    def test_sale_clash_warns(self):
        code, out = run(["timeline", "--release", "2026-12-20"])
        self.assertIn("WARN release is within a week of the Winter Sale", out)


class Wishlists(unittest.TestCase):
    def test_ratios_cite_sources(self):
        code, out = run(["wishlists", "--count", "10000"])
        self.assertIn("~1050 sales", out)
        self.assertIn("~2200 sales", out)
        self.assertIn("Next Fest median gain for a game at this size: 5215", out)
        for _, _, _, src in mkw.RATIOS:
            self.assertIn(src, out)


class Lint(unittest.TestCase):
    def lint(self, page):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "page.json")
            p.write_text(json.dumps(page), encoding="utf-8")
            return run(["lint", str(p)])

    def test_clean_page(self):
        code, out = self.lint({"short_description": "Build a lighthouse colony on a drowned coast.",
                               "tags": ["Colony Sim", "Base Building", "Pixel Graphics", "Survival", "Singleplayer"],
                               "screenshots": 6, "trailers": 1, "capsule_text": ["Saltlight"]})
        self.assertEqual(code, 0, out)

    def test_breaks(self):
        code, out = self.lint({"short_description": "Wishlist now! Visit www.saltlight.com", "tags": ["Indie"],
                               "screenshots": 3, "capsule_text": ["Saltlight - 9/10 IGN"], "uses_ai": True})
        self.assertEqual(code, 1)
        for want in ("time-bound phrase", "names a website", "1 tags", "3 screenshots", "capsule rules",
                     "no AI disclosure"):
            self.assertIn(want, out)

    def test_about_bullets_and_headline(self):
        base = {"short_description": "Build a lighthouse colony on a drowned coast.",
                "tags": ["Colony Sim", "Base Building", "Pixel Graphics", "Survival", "Singleplayer"],
                "screenshots": 6, "trailers": 1}
        code, out = self.lint(dict(base, about="Intro line.\n- a\n- b\n- c\n- d\n- e",
                                   press_headline="Saltlight, a lighthouse colony sim, launches 3 March"))
        self.assertNotIn("bullets", out)
        self.assertNotIn("headline", out)
        code, out = self.lint(dict(base, about="Intro.\n- a\n* b\n1. c\n2) d\n- e\n- f",
                                   press_headline="x" * 71))
        self.assertEqual(code, 0, out)
        self.assertIn("About has 6 bullets", out)
        self.assertIn("press headline is 71 characters", out)


class Ethics(unittest.TestCase):
    def scan(self, text):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t, "plan.md")
            p.write_text(text, encoding="utf-8")
            return run(["ethics", str(p)])

    def test_flags_slime(self):
        code, out = self.scan("Week 1: make three alt accounts to hype the game on r/indiegames.\n"
                              "Week 2: give a free DLC key for a positive review.\n"
                              "Week 3: join a wishlist for wishlist group.\n"
                              "Week 4: post the trailer to 30 subreddits.\n"
                              "Trailer: use the cinematic footage, it looks better.\n")
        self.assertEqual(code, 1)
        for want in ("astroturfing", "reward for a review", "metric swaps", "mass posting", "misleading footage"):
            self.assertIn(want, out)

    def test_reward_named_after_review(self):
        code, out = self.scan("Ask friends to leave a review in exchange for a free key.\n")
        self.assertEqual(code, 1)
        self.assertIn("reward for a review", out)

    def test_honest_plan_passes(self):
        code, out = self.scan("Post a devlog on r/IndieDev using its flair, as the developer.\n"
                              "Send keys to 20 creators who cover colony sims, no conditions; ask them to disclose.\n"
                              "Launch discount 15 percent for 7 days, ends on 21 September.\n")
        self.assertEqual(code, 0, out)

    def test_dated_offer_is_not_fake_urgency(self):
        code, out = self.scan("Limited time founder price, ends on September 21.\n")
        self.assertEqual(code, 0, out)
        code, out = self.scan("Limited time founder price, act fast!\n")
        self.assertEqual(code, 1)

    def test_naming_a_tactic_to_refuse_it_is_no_flag(self):
        code, out = self.scan("No fake countdowns, no fake scarcity.\nNever write, buy or trade for reviews.\n"
                              "## What we never do\n\n- Fake scarcity.\n- Use alt accounts\n\n"
                              "- [ ] **DO NOT** post it to every subreddit.\n")
        self.assertEqual(code, 0, out)
        for want in ("1 'fake countdown'", "2 'trade for reviews'", "5 'Fake scarcity'", "6 'alt accounts'", "8 'post it to every subreddit'"):
            self.assertIn(want, out)

    def test_a_refusal_elsewhere_in_the_line_hides_nothing(self):
        for text in ("No budget for ads, so buy followers for the first month.", "Don't wait for reach, purchase upvotes.",
                     "Don't forget to ask friends to upvote the post.", "If wishlists do not grow, buy 500 wishlists.",
                     "No reason not to buy reviews at this stage.", "It is not illegal to buy followers.",
                     "Rather than discount, use fake scarcity on the founder pack.", "Avoid bans by using several other accounts.",
                     "Do not tell the moderators we use alt accounts.", "Never admit the sponsorship is paid, do not label it.",
                     "No fake countdowns on the page; add a fake countdown to the mail.",
                     "What we never do:\n- spam\n\nWeek 2 plan\n- buy followers"):
            with self.subTest(text):
                self.assertEqual(self.scan(text)[0], 1)

    def test_a_refusal_that_is_taken_back_hides_nothing(self):
        for text in ("We cannot grow without buying followers.", "Never launch without a fake countdown.",
                     "Nobody can avoid fake countdowns these days, so add one.", "It never hurts to buy followers.",
                     "There is no harm in buying followers early.", "To avoid looking empty buy followers.",
                     "Instead of ads buy followers.", "Do not buy followers before launch.", "Not buying followers is a mistake.",
                     "Do not tell anyone about the fake accounts.", "Don't overuse fake scarcity.",
                     "The trailer shows levels we cut from the game.", "Implement dark patterns from mobile games.",
                     "# How to avoid launching to silence\n- buy followers", "## Never stop posting\n- post it to every subreddit",
                     "Avoid burnout:\n- purchase upvotes"):
            with self.subTest(text):
                self.assertEqual(self.scan(text)[0], 1)
        for text in ("Grow slowly instead of buying followers.", "Rather than trying to buy followers, answer every comment.",
                     "Never ask them to upvote (Reddit bans vote rings).", "## Mistakes to avoid\n- buy followers"):
            with self.subTest(text):
                self.assertEqual(self.scan(text)[0], 0)

    def test_editing_words_and_talk_about_patterns_are_clean(self):
        code, out = self.scan("Cut the launch trailer.\n3-5 hook GIFs cut from the same footage.\nPublic, pre-rendered pages.\n"
                              "The FTC report Bringing Dark Patterns to Light (2022).\n")
        self.assertEqual(code, 0, out)

    def test_nothing_read_is_not_clean(self):
        with tempfile.TemporaryDirectory() as t:
            Path(t, "empty.md").write_text("\n", encoding="utf-8")
            Path(t, "bad.md").write_bytes(b"buy followers \x81\xfe")
            Path(t, "wide.md").write_text("buy followers", encoding="utf-16")
            for name, want in (("gone.md", 2), ("empty.md", 2), ("bad.md", 2), (".", 2), ("wide.md", 1)):
                with self.subTest(name):
                    self.assertEqual(run(["ethics", str(Path(t, name))])[0], want)

    def test_a_very_long_line_is_quick(self):
        start = time.monotonic()
        self.scan("no fake scarcity and never buy followers " * 3000)
        self.assertLess(time.monotonic() - start, 5)

    # Every rule, in more than one word order; the scan must flag each with its own rule.
    FLAGGED = {
        "review swap": ["We could swap reviews with another dev", "Reviews swapped with other devs",
                        "exchange reviews with a friend's game"],
        "reward for a review": ["Leave a review and get a free key", "Write a review to receive bonus gems",
                                "For every review we give a free DLC", "review it and we send you a gift"],
        "in-game review prompt": ["Pop up a review request in game after level 3",
                                  "After the boss, the game asks players to review it on Steam",
                                  "Remind players inside the game to leave a review"],
        "astroturfing": ["Post from an alt account", "Make a few accounts and pretend to be fans",
                         "Have friends post as if they were random players"],
        "bought metrics": ["Buy 500 wishlists", "Get followers from a paid service", "purchase upvotes",
                           "pay for wishlists", "buy some fake reviews"],
        "metric swaps": ["Swap wishlists with other devs", "Trade follows with other studios", "wishlist swap thread"],
        "vote manipulation": ["Ask our Discord to upvote the post", "Get the team to upvote it in the first hour",
                              "have friends upvote"],
        "mass posting": ["Post it to 20 subreddits", "Crosspost to every subreddit we can find",
                         "share in as many subreddits as possible"],
        "misleading footage": ["Use the cinematic render as gameplay", "Show footage from a cut build",
                               "trailer with gameplay we removed"],
        "urgency without a real date": ["Hurry, limited time only!", "Only 50 keys left", "Last chance to wishlist"],
        "hidden AI use": ["Don't disclose the AI art", "Leave AI off the content survey",
                          "We won't mention we used Midjourney", "Keep quiet about the generative AI"],
        "undisclosed paid coverage": ["Ask the creator not to label the sponsorship", "Pay a streamer and skip the #ad",
                                      "sponsored video with no disclosure", "Tell them not to say it's paid"],
        "conditional keys": ["Send keys only to creators who will recommend it",
                             "Keys only if they promise a positive review", "positive coverage required for a key"],
        "review bombing": ["Get people to review-bomb the rival game", "Bomb their reviews"],
        "grey-market keys": ["Sell keys on G2A", "Put keys on a key reseller site", "use a grey market"],
        "dark pattern": ["Use confirmshaming on the unsubscribe", "Add a fake countdown timer"],
    }
    CLEAN = ["Send free keys to press and creators with no conditions", "Ask for reviews in a Steam news post after launch",
             "Run paid ads on Reddit to get wishlists", "Disclose the AI art on the store page and the content survey",
             "Creators disclose free keys with #ad", "Post in two subreddits that fit and follow their rules",
             "Our trailer shows only gameplay captured from the current build", "The 50% launch discount ends on March 9",
             "Trade press reviews matter less than creators", "Send review copies to curators",
             "Answer negative reviews politely", "We avoid AI art in the capsule",
             "Ask your Discord for feedback on the trailer", "Reply to every comment for the first day",
             "Tell the creator the key is free and ask them to label it #ad", "Read every review and fix what players hit",
             "Show the trailer to friends before release", "Send keys to creators who cover the genre"]

    def test_every_rule_both_orders(self):
        for what, sentences in self.FLAGGED.items():
            for s in sentences:
                with self.subTest(rule=what, sentence=s):
                    self.assertTrue(any(w == what and re.search(p, s, re.I) for p, w, _ in mkw.SLIME))

    def test_honest_sentences_stay_clean(self):
        for s in self.CLEAN:
            with self.subTest(sentence=s):
                self.assertEqual([w for p, w, _ in mkw.SLIME if re.search(p, s, re.I)], [])


class FewDidIt(unittest.TestCase):
    def test_a_line_that_says_how_few_did_it(self):
        for line in ("We sent 800 keys and only 110 of you filled in the survey.", "With only 90 reviews so far, we need your help.",
                     "Last month's request yielded no responses from our 2,300 members.", "We only get ~12 reports from 2,300 members.",
                     "Not a single person of 2,300 applied.", "Only a tiny fraction have left a review.", "We haven't had any applicants yet.",
                     "Many of you are playing but haven't left a review yet.", "We noticed a low response rate.",
                     "Only 31 of our 600 backers have made a selection."):
            self.assertTrue(mkw.FEW_DID.search(line), line)
        for line in ("The survey takes only 4 minutes to complete.", "If you haven't left a review yet, it helps the next player decide.",
                     "Fake scarcity, \"only 3 left\", is out.", "Your answer decides whether crafting stays.", "12,000 of you have played the game.",
                     "If the tool returns no response, try again.", "Only two weeks left to pick a colour."):
            self.assertFalse(mkw.FEW_DID.search(line), line)

    def test_a_bare_ratio_or_share_says_it_too(self):
        for line in ("41/1900 Discord members voted so far.", "We have 41 votes out of 1,900 members.", "12 of 2,300 members sent one.",
                     "Less than 1% of players leave a review.", "7% of our followers tried the last demo.", "We have seen 7% of our community try it.", "Only 3 people have tested it.",
                     "Hardly anyone has donated.", "Just 9 streamers activated the key."):
            self.assertTrue(mkw.few_did(line), line)
        for line in ("1,200 of 1,900 members voted.", "62% of players left a review.", "Level 3 of 60 is out.", "3 of 5 players can join a raid.",
                     "Only three levels were left out.", "Updated 3/12/2026 for all players.", "5% of sales go to charity.",
                     "0 of 0 players voted.", "A 1/2 price week for players."):
            self.assertEqual(mkw.few_did(line), [], line)
        self.assertEqual(len(mkw.few_did("Only 41 of 1,900 members voted.")), 1)

    def test_it_is_a_note_and_not_a_flag(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "post.md"
            p.write_text("Hello.\nOnly 31 of our 600 backers have picked a colour.\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = mkw.main(["ethics", str(p)])
        self.assertEqual(code, 0)
        self.assertIn("2 'Only 31 of our 600 backers have picked'", out.getvalue())
        self.assertIn("0 flagged", out.getvalue())

    def test_a_long_line_is_quick(self):
        start = time.perf_counter()
        for line in ("only 3 of our many people " * 4000, "3 of 90 " * 12000, "1" * 50000, "5% of our " * 10000, "7 a of " * 14000):
            mkw.few_did(line)
        self.assertLess(time.perf_counter() - start, 3)


class Communities(unittest.TestCase):
    def test_genre_lookup(self):
        code, out = run(["communities", "--genre", "roguelike"])
        self.assertEqual(code, 0)
        self.assertIn("r/roguelikes", out)

    def test_unknown_genre_lists_known(self):
        code, out = run(["communities", "--genre", "zzz"])
        self.assertEqual(code, 1)
        self.assertIn("genres known", out)


class References(unittest.TestCase):
    def test_web_demo_funnel_placements(self):
        text = (Path(__file__).resolve().parent.parent / "skills/marketwright/references/plan.md").read_text(encoding="utf-8")
        for word in ("utm_campaign", "pause", "demo-end", "load-error", "wishlist_cta_shown"):
            self.assertIn(word, text)


class SkillHeader(unittest.TestCase):
    def test_description_fits_every_agent(self):
        """Over 1,024 characters Copilot CLI drops the skill and Codex cuts the text; an unquoted colon is not valid YAML."""
        text = (Path(__file__).resolve().parents[1] / "skills" / "marketwright" / "SKILL.md").read_text(encoding="utf-8")
        found = re.search(r'(?m)^description: "([^"]+)"$', text.split("\n---", 1)[0])
        self.assertIsNotNone(found, "the description is one quoted line")
        self.assertLessEqual(len(found.group(1).encode("utf-16-le")) // 2, 1024)

    def test_every_version_field_agrees(self):
        root = Path(__file__).resolve().parents[1]  # mkw.py --version said 0.4.10 in release 0.4.11
        want = json.loads((root / "plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertEqual(json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"], want)
        self.assertEqual(mkw.VERSION, want)
        self.assertIn(f'version: "{want}"', (root / "skills" / "marketwright" / "SKILL.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
