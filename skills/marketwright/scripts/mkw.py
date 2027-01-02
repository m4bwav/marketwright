#!/usr/bin/env python3
"""marketwright CLI: the checkable parts of honest indie game marketing.

Standard library only (Python 3.9+). Every number it prints names its source; a number with no source is not printed.

  mkw.py assets <folder>                 match images to Steam asset sizes, list what is missing
  mkw.py timeline --release YYYY-MM-DD   milestones back from a release date (Next Fest, reviews, sales to avoid)
  mkw.py wishlists --count N             first-week and first-month sales ranges from published ratios
  mkw.py lint <page.json>                Steam page lint against Valve's written rules
  mkw.py ethics <plan.md>                flag tactics a community would call slimy, with the honest version
  mkw.py communities --genre G           communities for a genre, with their self-promotion rule and check date
"""
import argparse
import datetime as dt
import json
import re
import struct
import sys
from pathlib import Path

VERSION = "0.4.12"
HERE = Path(__file__).resolve().parent
KB = HERE.parent / "kb"

# Valve, partner.steamgames.com/doc/store/assets/standard and /assets (checked 2026-11-02).
ASSETS = [
    ("header capsule", 920, 430, True),
    ("small capsule", 462, 174, True),
    ("main capsule", 1232, 706, True),
    ("vertical capsule", 748, 896, True),
    ("page background", 1438, 810, False),
    ("library capsule", 600, 900, True),
    ("library hero", 3840, 1240, True),
    ("event cover", 800, 450, False),
    ("event header", 1920, 622, False),
]
ASSET_SRC = "partner.steamgames.com/doc/store/assets (checked 2026-11-02)"

# Ratios of sales to launch wishlists. (label, low, high, source)
RATIOS = [
    ("first week, median, Aug-Oct 2024 releases with 5k+ wishlists", 0.105, 0.105,
     "GameDiscoverCo via Game World Observer, 2024-12-06"),
    ("first week, median, 2024-25 releases with 25k+ wishlists", 0.15, 0.15,
     "GameDiscoverCo as cited by Inven Global, 2026-10-15"),
    ("first month, average per wishlist, 2023-25 cohort (126 games)", 0.22, 0.22,
     "Chris Zukowski's data via Inven Global, 2026-10-15 (was 0.45 for 2020-22)"),
]

# Median wishlists gained during the February 2026 Next Fest, by wishlists before it.
# howtomarketagame.com/2025/03/26/benchmarks-how-many-wishlists-can-i-get-from-steam-next-fest/ (updated 2026-04-08)
NEXTFEST = [(0, 999, 322, 71), (1000, 9999, 1006, 60), (10000, 99999, 5215, 36), (100000, None, 12882, 7)]

# Steam events with published dates, partner.steamgames.com/doc/marketing/upcoming_events (checked 2026-11-02).
NEXTFEST_DATES = [("2027-02-22", "2027-03-01"), ("2027-06-14", "2027-06-21")]
SALES = [
    ("Winter Sale", "2026-12-17", "2027-01-04"),
    ("Spring Sale", "2027-03-18", "2027-03-25"),
    ("Summer Sale", "2027-06-24", "2027-07-08"),
]


def image_size(path):
    """(width, height) of a PNG or JPEG, read from its header; None for anything else."""
    with open(path, "rb") as f:
        head = f.read(26)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b:
                return None
            marker = b[0]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                continue
            seg = f.read(2)
            if len(seg) < 2:
                return None
            n = struct.unpack(">H", seg)[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">xHH", f.read(5))
                return w, h
            f.seek(n - 2, 1)


def cmd_assets(a):
    folder = Path(a.folder)
    found, shots, other = {}, [], []
    for p in sorted(folder.iterdir()):
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg"):
            continue
        size = image_size(p)
        if not size:
            other.append((p.name, "unreadable"))
            continue
        w, h = size
        kind = next((k for k, aw, ah, _ in ASSETS if (aw, ah) == (w, h)), None)
        if kind:
            found.setdefault(kind, []).append(p.name)
        elif w >= 1920 and h >= 1080 and abs(w / h - 16 / 9) < 0.01:
            shots.append(p.name)
        else:
            other.append((p.name, "%dx%d" % (w, h)))
    bad = 0
    for kind, w, h, req in ASSETS:
        names = found.get(kind)
        mark = "ok  " if names else ("MISS" if req else "opt ")
        bad += (not names) and req
        print("%s %-17s %4dx%-4d %s" % (mark, kind, w, h, ", ".join(names or [])))
    ok_shots = len(shots) >= 5
    bad += not ok_shots
    print("%s screenshots       %d at 1920x1080 or larger, 16:9 (need 5)" % ("ok  " if ok_shots else "MISS", len(shots)))
    for name, why in other:
        print("??   %s: %s matches no Steam size" % (name, why))
    print("library logo is checked by eye: 1280 wide and/or 720 tall .png on transparency, no other words")
    print("source: " + ASSET_SRC)
    return 1 if bad else 0


def d(s):
    return dt.date.fromisoformat(s)


def business_days_before(day, n):
    while n:
        day -= dt.timedelta(days=1)
        if day.weekday() < 5:
            n -= 1
    return day


def cmd_timeline(a):
    rel = d(a.release)
    rows = []
    for name, s, e in SALES:
        if d(s) - dt.timedelta(days=7) <= rel <= d(e) + dt.timedelta(days=7):
            rows.append((rel, "WARN release is within a week of the %s (%s to %s): pick another date" % (name, s, e)))
    fest = None
    for s, e in NEXTFEST_DATES:
        if d(e) < rel:
            fest = (d(s), d(e))
    if a.nextfest:
        fest = (d(a.nextfest), d(a.nextfest) + dt.timedelta(days=7))
    live = rel - dt.timedelta(days=14)
    why = "latest day the Coming Soon page can go live (two weeks, Valve rule); aim for months earlier"
    if fest and fest[0] - dt.timedelta(weeks=5) < live:
        live = fest[0] - dt.timedelta(weeks=5)
        why = "latest day the Coming Soon page can go live: Next Fest needs a public page, set here with the demo review"
    rows.append((live, why))
    rows.append((business_days_before(live, 7), "submit the store page for review (7 business days ahead, Valve)"))
    rows.append((rel - dt.timedelta(days=7), "set the launch discount now if you want one (10 to 40 percent, 7 to 14 days)"))
    if fest:
        s, e = fest
        rows += [
            (s - dt.timedelta(weeks=5), "Next Fest: demo submitted for review, to be in the press preview (5 weeks)"),
            (s - dt.timedelta(days=11), "Next Fest press preview starts (11 days before)"),
            (s - dt.timedelta(weeks=3), "Next Fest: last day to submit the demo for review (3 weeks)"),
            (s, "Next Fest starts (one per game, ever; the game must still be unreleased when it ends)"),
            (e, "Next Fest ends"),
        ]
    else:
        rows.append((rel, "no published Next Fest ends before this release; check the events page for newer dates"))
    rows.append((rel, "RELEASE (press Release App yourself; wishlisters get an email)"))
    today = dt.date.today()
    for day, what in sorted(rows):
        late = "  (past)" if day < today else ""
        print("%s  %s%s" % (day.isoformat(), what, late))
    print("sources: partner.steamgames.com/doc/store/coming_soon, /store/releasing, /marketing/upcoming_events/nextfest, "
          "/marketing/discounts (checked 2026-11-02)")
    return 0


def cmd_wishlists(a):
    n = a.count
    print("launch wishlists: %d" % n)
    for label, lo, hi, src in RATIOS:
        print("  %-62s ~%d sales  (x%.3g; %s)" % (label, round(n * lo), lo, src))
    for lo, hi, med, cnt in NEXTFEST:
        if n >= lo and (hi is None or n <= hi):
            print("  Next Fest median gain for a game at this size: %d wishlists (n=%d; Zukowski survey of Feb 2026 fest)"
                  % (med, cnt))
    print("these are medians of other games, not a forecast; quote a range and the source, never one number")
    return 0


PHRASES_TIMED = re.compile(r"\b(now available|available now|out now|wishlist now|coming soon|on sale)\b", re.I)
LINK = re.compile(r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|io|gg|games)\b)", re.I)
CAPSULE_BANNED = re.compile(r"(\d(\.\d)?\s*/\s*10|\b\d{2,3}\s*%|award|winner|goty|metacritic|wishlist|buy now|sale|"
                            r"pre-?order|prepurchase|out now|available)", re.I)


def cmd_lint(a):
    page = json.loads(Path(a.page).read_text(encoding="utf-8"))
    out = []

    def say(level, msg):
        out.append((level, msg))

    short = page.get("short_description", "")
    if not short:
        say("ERROR", "no short description")
    elif len(short) > 300:
        say("WARN", "short description is %d characters; Valve says a few hundred, keep it near 300 or under" % len(short))
    if PHRASES_TIMED.search(short):
        say("WARN", "short description has a time-bound phrase (%s); Valve asks to avoid them" % PHRASES_TIMED.search(short).group(0))
    for field in ("short_description", "about"):
        m = LINK.search(page.get(field, ""))
        if m:
            say("ERROR", "%s links or names a website (%s); Valve bans links in the description" % (field, m.group(0)))
    tags = page.get("tags", [])
    if len(tags) < 5:
        say("ERROR", "%d tags; at least 5 are required before launch" % len(tags))
    elif len(tags) > 20:
        say("WARN", "%d tags; only the top 20 count" % len(tags))
    shots = page.get("screenshots", 0)
    if shots < 5:
        say("ERROR", "%d screenshots; at least 5 are required" % shots)
    for text in page.get("capsule_text", []):
        m = CAPSULE_BANNED.search(text)
        if m:
            say("ERROR", "capsule text '%s' breaks the capsule rules (%s): only art, the name and an official subtitle" % (text, m.group(0)))
    if page.get("trailers", 0) < 1:
        say("WARN", "no trailer; the first trailer autoplays muted and becomes the micro trailer")
    if page.get("first_trailer_gameplay") is False:
        say("WARN", "the first trailer is not mostly gameplay; Valve highly recommends it is")
    bullets = [l for l in page.get("about", "").splitlines() if re.match(r"\s*([-*\u2022]|\d+[.)])\s", l)]
    if len(bullets) > 5:
        say("WARN", "About has %d bullets; five or fewer short ones get read, the rest skimmed (book rule, unverified)" % len(bullets))
    head = page.get("press_headline", "")
    if len(head) > 70:
        say("WARN", "press headline is %d characters; keep it near 70 so it shows whole in inboxes and search (book rule, unverified)" % len(head))
    if page.get("uses_ai") and not page.get("ai_disclosure"):
        say("ERROR", "the game uses AI content players see but the page has no AI disclosure")
    for level, msg in out:
        print("%-5s %s" % (level, msg))
    print("%d errors, %d warnings. sources: partner.steamgames.com/doc/store/page/description, /store/tags, "
          "/store/assets/rules, /store/trailer, /gettingstarted/contentsurvey (checked 2026-11-02)"
          % (sum(l == "ERROR" for l, _ in out), sum(l == "WARN" for l, _ in out)))
    return 1 if any(l == "ERROR" for l, _ in out) else 0


def near(a, b, gap=40):
    """a and b in either order, at most gap characters apart in one sentence."""
    w = r"[^.\n]{0,%d}" % gap
    return r"(?:%s)%s(?:%s)|(?:%s)%s(?:%s)" % (a, w, b, b, w, a)


REVIEW = r"\breview(s|ed|ing)?\b(?! cop(y|ies)| keys?)"
REWARD = r"\b(free|reward\w*|bonus|gems?|coins?|dlc|keys?|gifts?|prizes?|discount|skins?)\b"
AI = r"\b(ai|generative|gen-?ai|midjourney|stable diffusion|chatgpt)\b"
PAID = r"\b(paid|sponsor\w*|gifted|free keys?|partnership|pay(ing)? (an? |the )?(streamer|creator|youtuber|influencer)s?)\b"
SAY = r"(disclos\w*|mention\w*|tell\w*|say\w*|label\w*|list\w*|tag\w*|#ad)"

# (pattern, what it is, honest version). Grey-zone rows say so. Each rule matches both word orders
# (near); tests/test_mkw.py holds a flagged and a clean sentence set for every rule.
SLIME = [
    (near(r"\bswap\w*|\b(?<!in )exchang\w*|\btrad(e|es|ed|ing)\b(?! press)", REVIEW, 25), "review swap",
     "Ask for reviews only outside the game, with no reward and no swap. Steam bans incentivised reviews; the FTC rule (16 CFR 465) bans paid or fake ones."),
    (near(REWARD, r"\b(leave|leaving|write|writing|post|posting|for (a|every|each|your)|in exchange for|in return for|if you leave)\s+"
               r"(a |an |your |their |us )?(steam |positive |good |5-star )?reviews?\b")
     + r"|review (it|us|the game)\b[^.\n]{0,40}\b(get|receive|unlock|we (send|give))|" + REVIEW
     + r"[^.\n]{0,30}\b(in exchange for|in return for|to (get|unlock|receive))\b", "reward for a review",
     "No reward of any kind for a review (Steam rule). Ask once, in a news post or newsletter, never in the game."),
    (near(r"in[- ]game|inside the game|from the game|the game (asks|prompts|shows|reminds)|pop[- ]?ups?", r"\breview", 50),
     "in-game review prompt",
     "Steam bans asking for reviews from inside the game. Ask in a Steam news post, devlog or newsletter."),
    (r"sock ?puppet|alt(ernate)? accounts?|fake accounts?|second account|burner accounts?|"
     r"\b(make|making|create|creating|open|use|using|from|with)\b[^.\n]{0,20}\b(several|a few|multiple|extra|other|new)\b[^.\n]{0,10}accounts|"
     r"\b(pose|posing|pretend\w*)( to be| as)( an?)? (\w+ )?(players?|fans?|customers?)\b|"
     r"as if (they|we|i) (were|was) (an? )?(\w+ )?(players?|fans?|customers?)\b", "astroturfing",
     "Post as yourself, say you are the developer every time. Communities find sock puppets (the 2025 Trap Plan case) and the ban follows."),
    (r"astroturf", "astroturfing", "Post as yourself and say you made it."),
    (r"\b(buy\w*|bought|purchas\w*|pay(ing)? for)\s+(\d[\d,k]*\s+|some\s+|more\s+|fake\s+|cheap\s+)*"
     r"(wishlists|followers|likes|upvotes|views|reviews|subscribers)\b|"
     r"(followers|wishlists|upvotes|views|likes|subscribers)[^.\n]{0,30}\b(paid|follower|bot) (service|accounts?|farm)|"
     r"bot (followers|upvotes|views|accounts)", "bought metrics",
     "Never buy followers, views, upvotes or wishlists: the FTC rule bans fake social indicators, and fake wishlists wreck the numbers you plan with."),
    (near(r"\bswap\w*|\btrad(e|es|ed|ing)\b|\bexchang\w*", r"\b(wishlists?|follows?|followers|upvotes?|subs|subscribers)\b", 25)
     + r"|wishlist[- ]for[- ]wishlist|w4w|follow[- ]for[- ]follow|f4f|upvote[- ]for[- ]upvote|sub4sub", "metric swaps",
     "Skip swaps: the wishlists come from people who will not buy, and Steam reads them as real interest."),
    (r"(vote|upvote) ring|brigad|\b(ask|get|have|tell)\w*\b[^.\n]{0,30}\b(friends|discord|the team|server|community|everyone|family)\b"
     r"[^.\n]{0,20}\bupvot", "vote manipulation",
     "Never organise votes. Share the post where people can find it and let it stand on its own."),
    (r"(post|share|crosspost|spam)\w*[^.\n]{0,30}\b(every|all|many|\d{2,}|as many)\b[^.\n]{0,15}\b(subreddits?|subs|communities|servers|forums|groups)\b",
     "mass posting",
     "Pick the two or three communities where the game fits, read each one's rules, use their flair and threads, answer comments, space posts out."),
    (r"pre-?rendered(?! (?:html|pages?|site))|cinematic (footage|trailer)|target render|bullshot|(fake|mock|staged)[- ]gameplay|not (actual|real) gameplay|"
     r"render\w*[^.\n]{0,30}\bas (actual |real |in-game )?gameplay|"
     r"\btrailer\b[^.\n]{0,15}\b(show|use|ha[sd]|have|includ|featur|contain)\w*\b[^.\n]{0,40}\b(we|i|was|were|been|since|later) (since |later )?(cut|removed|dropped|scrapped)\b|"
     + near(r"\b(footage|gameplay|scenes?|clips?)\b", r"\b(we|i|since|later|was|were|been|got) (cut|removed|dropped|scrapped)\b|\b(cut|removed|dropped|scrapped) "
            r"(builds?|versions?|content|features?|levels?|areas?|modes?|bosses|boss|mechanics?|from (the )?(game|build|release))\b", 30), "misleading footage",
     "Show the game as it plays. Label early footage (work in progress). A disclaimer does not cure a misleading ad (ASA, Playrix 2020)."),
    (r"(fake|artificial) (scarcity|urgency)|only \d+ (copies|keys) left|\bhurry\b|(last chance|limited time|ending soon)(?![^.\n]{0,60}\b(until|ends?|on) \w+ \d)", "urgency without a real date",
     "Grey zone: a real offer is fine. Give the true end date and keep it; never fake stock or countdowns."),
    (near(r"(don'?t|do not|won'?t|will not|never|without|not to|no need to|skip)\s+(\w+\s+)?" + SAY
          + r"|\bhid(e|ing)\b|keep (it )?(quiet|secret)|\bleave\b[^.\n]{0,15}\boff\b|no one will know", AI)
     + r"|\bleave\b[^.\n]{0,20}" + AI + r"[^.\n]{0,20}\boff\b|without disclosing", "hidden AI use",
     "Disclose AI content players see on Steam's content survey, the store page and the press kit. Hiding it is what turned the backlash cases."),
    (near(r"\b(don'?t|do not|won'?t|not|never|without|skip|no)\b[^.\n]{0,15}" + SAY + r"|\bno (disclosure|label)", PAID),
     "undisclosed paid coverage",
     "Paid or gifted coverage is disclosed (#ad, the platform's paid partnership label). FTC and ASA both require it; ask creators to disclose free keys."),
    (r"(only|just) (positive|good) reviews|"
     + near(r"\bkeys?\b|\bcop(y|ies)\b", r"\b(only|if|as long as|provided)\b[^.\n]{0,40}\b(positive|good|recommend\w*|favou?rable)\b"
            r"|\b(positive|good|favou?rable)\b[^.\n]{0,25}\b(required|only)\b"), "conditional keys",
     "Send keys with no condition on the verdict. Steam allows press and creator copies; a condition on the verdict makes it a paid review."),
    (r"review[- ]?bomb|bomb\w* (their|its|the|his|her) reviews", "review bombing",
     "Never organise or invite review bombs, for or against anyone."),
    (r"\bg2a\b|kinguin|eneba|key resell\w*|(grey|gray)[- ]market", "grey-market keys",
     "Sell through Steam and stores you trust; send creator keys yourself, log them, and vet requesters (Valve warns of fake journalists)."),
    (r"\b(use|using|add|adding|apply|borrow|try|copy|implement|include|build|employ|leverage|need|a few|some|our) [^.\n]{0,20}\bdark patterns?|confirmshaming|fomo (pop|timer)|fake (countdown|timer)|pay to (skip|win)[^.\n]{0,20}nag", "dark pattern",
     "Remove it. A store page or game that tricks players costs more goodwill than it earns."),
]


# A plan that names a tactic to refuse it is an honest plan: "No fake countdowns", or a list under "What we never do".
NEVER = (r"\b(?:no|(?<!reason )not|never|avoid\w*|without|nor|refus\w+|reject\w*|forbid\w*|forbidden|bans?|banned|prohibit\w*|cannot|instead of|rather than|(?:do|does|did|must|should|will|would) not)\b"
         r"|\b(?:don|won|can|doesn|didn|shouldn|mustn|wouldn)['\u2019]?t\b")
# at most five words between the refusal and the tactic, none of which turns the sentence round ("no budget, so buy followers");
# a comma only inside a list that ends in "or" ("never write, buy or trade for reviews")
REFUSED = re.compile(r"(?P<no>" + NEVER + r")(?! (?:too|harm|shame|ban|rule|law|hurts?|look\w*|seem\w*|appear\w*|being|only|just|matter|problem|longer|need|one|reason|budget|enough|forget|hesitate|wait|stop|worry|miss|be))"
                     r"[\s\"'\u201c*_(:]*(?P<mid>(?:(?!(?:without|hide|hiding|tell|notice|overuse|same|harm|hurts?|look\w*|so|but|just|then|until|unless|because|by|with|who|hurt|if|when|and|not|no|we|i|illegal|against|wrong|bad|afraid|shy|admit|mention|reveal|disclose|say)\b)"
                     r"[\w/'\u2019-]+(?:,(?=[^.;:!?\n]*\bor\b[^,]*$))?[\s\"*_(]+){0,5})$", re.I)
# the refusal is taken back: by a no in front of it ("we cannot grow without ..."), or by a condition behind the tactic ("... before launch")
TURNED = re.compile(r"(?:" + NEVER + r"|\b(?:nobody|no one|hard to|impossible to)\b)[^.;:!?,()\n]{0,40}$", re.I)
REOPENED = re.compile(r"\w*[^.;:!?,\n]{0,12}\b(?:before|until|yet|twice|too (?:early|soon|late|many|much|often)|(?:is|was|would be) a (?:mistake|waste|missed))\b", re.I)
REFUSED_AFTER = re.compile(r"\w*[*_\s]*(?:to avoid|(?:is|are) (?:banned|forbidden|prohibited|not allowed|off the table)|(?::|-|\u2013|\u2014) never)\b", re.I)
REFUSAL_HEAD = re.compile(r"(?<!how to )\bavoid\b(?=\W*$| (?:these|this|those|doing|using|at)\b| ?[(\[\u2013\u2014-])|"
                          r"(?:\bnever\b|\bdon['\u2019]?ts?\b|\bdo not\b)(?! (?:stop|skip|miss|mind|forget|wait|worry|run|be|let|just|panic|overthink)\b)|"
                          r"\bnot to do\b|\bwon['\u2019]?t\b|\bred lines?\b|\bno-?gos?\b|\brefus|\bforbidden\b|\bbanned\b|\bprohibited\b", re.I)


def refuses(before, after):
    """Does the text around a tactic rule it out? When in doubt, no: a flag too many costs one look, a hidden tactic costs the gate."""
    if REFUSED_AFTER.match(after):
        return True
    m = REFUSED.search(before)
    if not m or REOPENED.match(after):
        return False
    no = m.group("no").lower()
    if no in ("instead of", "rather than") and re.sub(r"\b(?:trying|paying|going|to|a|an|the|any|some|more|your|our)\b", "", m.group("mid").lower()).strip():
        return False  # "instead of ads buy followers"
    return not (re.match(r"without|avoid|ban|refus|reject|forbid|prohibit", no) and TURNED.search(before[:m.start()]))


def scan_ethics(text):
    """(line, rule, words, honest version, refused) for each tactic a line names; refused: the plan names it to rule it out."""
    hits, head = [], False
    for n, line in enumerate(text.splitlines(), 1):
        bare = line.strip()
        item = re.match(r"(?:[-*+>|]|\d+[.)])\s", bare)
        if bare.startswith("#") or (bare and not item and re.search(r":[*_\s]*$", bare)) or re.fullmatch(r"(\*\*|__).+\1", bare):
            head = bool(REFUSAL_HEAD.search(bare))
        elif bare and not item:
            head = False
        for pat, what, honest in SLIME:
            found = [(m, bool(head and item or refuses(line[max(0, m.start() - 200):m.start()], line[m.end():m.end() + 80])))
                     for m in re.finditer(pat, line, re.I)]
            if found:  # one planned use outweighs any refusal in the same line
                m, refused = min(found, key=lambda x: x[1])
                hits.append((n, what, m.group(0), honest, refused))
    return hits


# A post that says how few did it tells the reader that not doing it is normal (kb/wording.md).
_N = (r"(?:[~\u2248]?\d[\d,.]*\s*%?|one|two|three|a (?:few|handful|(?:small|tiny) (?:fraction|handful|number|minority)))"
      r"(?![\w,.])(?!\s*(?:minutes?|mins?|seconds?|hours?|days?|weeks?|clicks?|steps?|questions?|spots?)\b)")
_DID = (r"(?:filled|answer(?:ed|s)|respon(?:ded|ses?)|repl(?:ied|ies)|review(?:ed|s)|left (?!(?:at|in|for|to|until|out|over)\b)[a-z]+|submi(?:tted|ssions?)|appl(?:ied|icants?|ications?)|voted|"
        r"wishlisted|opened|clicked|joined|signed|picked|chose|chosen|selected|checked|completed|shared|returned|reports|reported|surveys|"
        r"tested|tried|played|donated|activated|contributed|entered|sent|backed)")
_WHO = r"(?:backers|players|members|readers|fans|subscribers|testers|followers|people|users|streamers|creators|customers|owners|volunteers|community)"
_GOT = r"(?:responses?|replies|answers|applicants?|applications|takers|reviews|surveys|submissions|volunteers)"
FEW_DID = re.compile(
    r"\b(?:only|just|fewer than|less than|barely|a mere)\s+(?:(?:get|got|had|received|have)\s+)?%s[^.!?\n]{0,60}\b%s\b"
    r"|\b(?:only|just|barely)\s+%s\s+(?:out )?of (?:you\b|(?:our |the )?(?:\d[\d,]*\s+)?(?:\w+ )?(?:backers|players|members|readers|fans|subscribers|testers|followers)\b)"
    r"|\b(?:yielded|brought|got|received|had|heard|with|saw)\s+(?:back\s+)?(?:(?:from\s+)?(?:no|zero|few|hardly any)|no more than \w+)\s+%s\b"
    r"|(?:n.t|\bnot|\bnever) (?:\w+ )?(?:had|got|gotten|received|seen) (?:any|a single|one) %s\b|\blow response rate\b"
    r"|\b(?:nobody|no one|hardly any(?:one|body)|almost (?:no one|nobody)|not (?:one|a single)|none of (?:you|our))\b(?: [^\s.!?]+){0,6}? (?:filled|answered|responded|replied|reviewed|submitted|applied|voted|signed up|volunteered|clicked|opened|tested|tried|played|donated|contributed)\b"
    r"|\b(?:many|most|few) (?:of (?:you|our)|players|people|backers|members)\b[^.!?\n]{0,40}\b(?:haven.t|have not|didn.t|did not|never)\b" % (_N, _DID, _N, _GOT, _GOT), re.I)
# The same said as a bare ratio or share: "41/1900 members voted", "7% of our followers tried it".
RATIO = re.compile(r"(?<![\w.,/$])(\d[\d,]*)(?: [a-z]+){0,2}\s*(?:/|\b(?:out )?of)\s*(?:our |the |all )?(\d[\d,]*)(?: [\w-]+){0,2} %s\b" % _WHO, re.I)
SHARE = re.compile(r"(?<![\w.,])(\d+(?:\.\d+)?)\s*%% of (?:you\b|(?:our |the |all )?(?:[\w-]+ )?%s\b)[^.!?\n]{0,40}\b(?:%s|leave|wrote|write|try)\b" % (_WHO, _DID), re.I)


def few_did(line):
    """The words in one line that tell a reader how few people did the thing asked for."""
    hits = [(m.start(), m.group(0)) for m in FEW_DID.finditer(line)]
    spans = [m.span() for m in FEW_DID.finditer(line)]
    for rx in (RATIO, SHARE):
        for m in rx.finditer(line):
            part = float(m.group(1).replace(",", "") or 0)
            whole = float(m.group(2).replace(",", "") or 0) if rx is RATIO else 100.0
            if whole >= 20 and part < whole / 2 and not any(a < m.end() and m.start() < b for a, b in spans):
                hits.append((m.start(), m.group(0)))
    return [t for _, t in sorted(hits)]


def cmd_ethics(a):
    try:
        raw = Path(a.plan).read_bytes()
        text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        print("cannot read %s: %s" % (a.plan, exc), file=sys.stderr)
        return 2
    if not text.strip():
        print("%s is empty: nothing was scanned" % a.plan, file=sys.stderr)
        return 2
    every = scan_ethics(text)
    hits = [h[:4] for h in every if not h[4]]
    refused = {h[0]: h[2] for h in every if h[4] and h[0] not in {x[0] for x in hits}}
    seen = set()
    for n, what, frag, honest in hits:
        if (n, what) in seen:
            continue
        seen.add((n, what))
        print("line %d: %s ('%s')\n  honest version: %s" % (n, what, frag, honest))
    if refused:
        print("not counted, the plan names them to refuse them (read these lines to be sure): "
              + "; ".join("%d '%s'" % r for r in sorted(refused.items())))
    few = [(n, t) for n, line in enumerate(text.splitlines(), 1) for t in few_did(line)]
    if few:
        print("not counted. In a text for readers, delete the sentence with these words (it makes not doing it look normal) and say there "
              "what the reader's answer changes: " + "; ".join("%d '%s'" % r for r in few[:8]))
    print("%d flagged. The scan finds words, not intent: still ask of every step, would this embarrass you if the "
          "community saw how it was done?" % len(seen))
    return 1 if seen else 0


def cmd_communities(a):
    rows = json.loads((KB / "communities.json").read_text(encoding="utf-8"))
    g = a.genre.lower()
    picked = [r for r in rows if any(g in x.lower() for x in r["genres"]) or ("general" in r["genres"] and a.general)]
    if not picked:
        print("no community listed for '%s'; genres known: %s" % (a.genre, ", ".join(sorted({x for r in rows for x in r["genres"]}))))
        return 1
    for r in picked:
        alive = r.get("alive", "not probed")
        print("%-24s %-9s self-promo %-10s %s | alive: %s | rule checked %s (%s)" % (
            r["name"], r["platform"], r["self_promo"], r["rule_summary"], alive, r["checked"], r["confidence"]))
    print("read each community's rules page yourself before posting; rules change and these were not all read live")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="mkw.py", description=__doc__.split("\n")[0])
    p.add_argument("--version", action="version", version="mkw.py " + VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("assets", help="match images to Steam's asset sizes and list what is missing"); s.add_argument("folder"); s.set_defaults(f=cmd_assets)
    s = sub.add_parser("timeline", help="milestones back from a release date: Next Fest, reviews, sales to avoid"); s.add_argument("--release", required=True); s.add_argument("--nextfest")
    s.set_defaults(f=cmd_timeline)
    s = sub.add_parser("wishlists", help="first-week and first-month sales ranges from published ratios"); s.add_argument("--count", type=int, required=True); s.set_defaults(f=cmd_wishlists)
    s = sub.add_parser("lint", help="check a Steam page against Valve's written rules"); s.add_argument("page"); s.set_defaults(f=cmd_lint)
    s = sub.add_parser("ethics", help="flag tactics in a plan that a community would call slimy, with the honest version"); s.add_argument("plan"); s.set_defaults(f=cmd_ethics)
    s = sub.add_parser("communities", help="communities for a genre, with their self-promotion rule and its check date"); s.add_argument("--genre", required=True)
    s.add_argument("--general", action="store_true", help="also list the general indie spaces")
    s.set_defaults(f=cmd_communities)
    a = p.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
