# Changelog: marketwright

Related: [RESEARCH.md](RESEARCH.md), [LEARNINGS.md](LEARNINGS.md), [TESTS.md](TESTS.md).

Every change to [SKILL.md](SKILL.md) and its companions, newest first, each with the reason (`R-`, `L-`, `T-` ids or "user request"). Entry shape: `### C-YYYYMMDD-n · date · summary`, then `because:`, `files:`, one sentence.

### C-20270102-1 · 2027-01-02 · What wording is worth; a note on lines that say how few did it (0.4.12)
- because: R-20270102-1. Nothing here said what copy can do, so one of two local models answered "does a countdown sell" and "is this wording proven" with invented gains of 10 to 40% in ten of ten answers, and in 43 of 80 texts that ask players for something the two told them how few had done it ("only 110 of you answered")
- files: kb/wording.md (new), links in SKILL.md, references/store.md, references/reach.md, kb/ethics.md; scripts/mkw.py (`FEW_DID`, a note in `ethics`), tests/test_mkw.py, README.md, version fields
- With the page the same two models did so in 15 of 80, all 15 by one of the two; on two tasks written after the page 6 of 20 instead of 14 of 20. Examples of the wrong line were taken out of the page again: that model copied them into other texts. No invented gain was left in those answers.
- The step that does the work is the scan: on five more tasks the page alone took one model from 3 of 15 texts to 0 and left the other at 9 of 15 (6 without it), now as a bare "41/1900 members voted" or "7% of our followers". `ethics` names those too (`few_did`), and one rewrite after the note cleaned 8 of 9.
- `ethics` names such a line, without counting it as a flag. It found all 15 of those, 1 harmless line in 204 plans of other makers, and misses "12 of 2,300 members sent one" without an "only". Told to delete the sentence, the model mended 10 of 15 drafts; told only what is wrong with it, 1 of 12.
- `mkw.py --version` said 0.4.10 in release 0.4.11; a test now compares every version field.
- Evals not rerun: description unchanged.

### C-20270101-1 · 2027-01-01 · The ethics scan reads a refusal as a refusal (0.4.11)
- because: run over 113 marketing, launch and retention plans of other makers on GitHub, the scan raised 65 flags and about three of them were real. "No fake countdowns" was flagged, and so was "cut the launch trailer"
- files: scripts/mkw.py (`scan_ethics`), kb/ethics.md (Grey zones), tests/test_mkw.py, version fields; decision: the repository's `ai-docs/decisions/2027-01-01-refused-tactics-are-listed.md`
- A tactic the plan rules out ("never", "do not", a list under "What we avoid") is listed on a line of its own and no longer counted. The word "cut" counts only for content that was cut from the game, and "dark pattern" only when the plan means to use one. Same 113 plans: 13 flags, 23 refusals listed. 117 fresh plans: 14 flags (42 before), 18 refusals, every one read and right. Of 15 tricky real uses written afterwards it flags 13, one more is on the refusal line, and one is missed, as before.
- A refusal that is taken back counts as a plan again: "we cannot grow without buying followers", "do not buy followers before launch", "instead of ads buy followers", a list under "How to avoid launching to silence". A second reader's 50 such lines: 26 flagged before this, 47 after; 14 fresh ones: 13. The flags on the 230 plans stayed the same; 154 more plans gave 22 refusals, all read and right.
- A plan that is missing, empty or no text ends with exit 2; an empty one had passed as clean.
- From Eyal, Hooked (2014), ch. 2 and 5: one line on calling players back. Rules for guilt notices, imported contacts, ticked boxes and prices timed to attachment were written and dropped: 2 hits in the 113 plans, neither a plan to use one.

### C-20261222-2 · 2026-12-22 · The help explains every command (0.4.10)
- because: `--help` is what an agent reads first, and it printed bare names there, so what a command does had to be guessed or read from the source
- files: scripts/mkw.py, tests/test_mkw.py, version fields
- `--help` explains its six commands. A test fails when a command has no such line.

### C-20261222-1 · 2026-12-22 · The description fits every agent (0.4.9)
- because: Copilot CLI drops a skill whose description is over 1,024 characters (the limit of the Agent Skills format) and Codex cuts it there, so the skill was missing in one agent and lost its last triggers in the other (https://docs.nvidia.com/skills/skillevaluator/harness-check)
- files: SKILL.md (description), tests/test_mkw.py, version fields
- The description went from 1065 to 1011 characters and keeps its triggers. One of them now says 'how many copies will 5000 wishlists sell'.

### C-20261221-1 · 2026-12-21 · Text-game trailers; demo-centred third-party events (0.4.8)
- because: a developer's trailer write-up (https://www.realmcreationstudios.com/p/sixty-four-seconds) and Steam's post on third-party events
- files: references/trailer.md (step 3), kb/steam.md (Next Fest and themed fests), version fields

### C-20261218-1 · 2026-12-18 · Next Fest: February 2027 cancelled, June 2027 deadlines
- because: R-20261218-1
- files: kb/steam.md (Next Fest and themed fests)

### C-20261205-1 · 2026-12-05 · Budget counts only read text (0.4.7)
- because: user request (yellow size rows came from scripts and content that never enter the model's context)
- files: scripts/budget.py
- The size budget counts only what an agent reads. The installed-folder KB row is now "readable markdown in skills/, KB" (.md and .txt under skills/, evals and fixtures excluded; green 100, yellow 175, 65 KB today). Raw installed size, tracked repository size and the largest file under skills/ are info rows: printed, never yellow, red only past an accident ceiling (installed 5 MB, repository 20 MB, any file under skills/ 1 MB). No skill content changed.

### C-20261119-1 · 2026-11-19 · Web demo wishlist funnel
- because: user request (technique harvest 2026-11-19, demo wishlist funnel)
- files: references/plan.md, tests/test_mkw.py
- Plan: wishlist button on pause, demo-end and load-error screens of a web demo, one utm_campaign per placement, paired with a shown-and-clicked event.

### C-20261118-1 · 2026-11-18 · Channel tagging, cross-promotion, before-and-after comparisons (0.4.6)
- because: user request (book round 21); Levinson, Guerrilla Marketing (4th ed., 2007), ch. 3, 14; Eisenberg and Quarto-vonTivadar, Always Be Testing (2008), ch. 11, 45; book rules, unverified
- files: references/plan.md, references/store.md
- Plan: one UTM tag per link and cut dead channels, disclosed cross-promotion with matched developers; store: a version swap is a before and after with a written hypothesis, one change, equal whole weeks.

### C-20261113-1 · 2026-11-13 · Indie Game Developer Handbook (0.4.5)
- because: user request (book harvest indie-dev-handbook); Hill-Whittall, Indie Game Developer Handbook (2015), chs. 2-4; book rules, unverified
- files: references/reach.md, references/trailer.md, references/plan.md, references/store.md, scripts/mkw.py (lint), tests/test_mkw.py
- Reach: tell reviewers when a patch fixes what they named; trailer: no licensed commercial music; plan: an unsure date is a risk, announce a window; lint warns on more than five About bullets and a press headline over 70 characters.

### C-20261112-1 · 2026-11-12 · In-engine capture before the cut (0.4.4)
- because: user request (technique harvest 2026-11-12, C-20261112-E)
- files: SKILL.md (Call, do not copy)
- Clips are captured in engine (Unity Recorder or a scripted camera) to a clips folder, then cut with cinewright-edit; posting stays the owner's.

### C-20261106-1 · 2026-11-06 · Sfxwright, when installed (0.4.3)
- because: user request
- files: references/trailer.md (sfxwright note)
- Hand sound effects to sfxwright when present and read its sounds.json; this plugin's own steps stay as the fallback.

### C-20261103-9 · 2026-11-03 · Overdeliver: plan across the catalogue (0.4.2)
- because: user request (book changes pre-approved); everscout beat indie-game-marketing, books/overdeliver (Kurtz 2019), the one change earlier Overdeliver reads (#15, #16) had not made
- files: references/plan.md
- Plan: the players a launch earns are the next game's first audience; judge channels across the catalogue.

### C-20261103-8 · 2026-11-03 · Futter, The GameDev Business Handbook (0.4.1)
- because: user request (book changes pre-approved); learnings in the everscout beat indie-game-marketing, books/the-gamedev-business-handbook-michael (Futter 2017)
- files: references/plan.md, references/store.md, references/reach.md, kb/ethics.md, SKILL.md (metadata.version was stale at 0.2.0)
- Plan: shows, break-even, date slips, Early Access, ports, crowdfunding, publishers; store: other stores' copy and ratings; reach: two press waves, follow-ups, embargo, gaffes, who joins; ethics: unconfirmed features. 2017 figures marked dated.

### C-20261103-7 · 2026-11-03 · first beat scan into data, plan, reach, store (0.4.0)
- because: everscout beat indie-game-marketing, first scan (11 notes in ~/.everscout/data/indie-game-marketing/notes)
- files: kb/data.md (D12-D18), references/plan.md, references/reach.md, references/store.md
- October 2026 Next Fest benchmarks and AI disclosure share; paid ads and paid showcase anecdotes; Roblox Sponsored Ads retention report; Steamworks onboarding up to 30 business days; capsule judged at real size and traffic read by surface.

### C-20261103-6 · 2026-11-03 · ethics scan matches both word orders (0.4.0)
- because: HANDOFF next step 3; a probe of 55 reordered sentences flagged only 17
- files: scripts/mkw.py, tests/test_mkw.py
- Each rule now built with near() (either order, one sentence); unit tests carry a flagged set per rule and 18 honest sentences that must stay clean.

### C-20261103-5 · 2026-11-03 · two more books (0.3.0)
- because: user request (books provided 2026-11-03); notes in ai-docs/reading (Video Game Marketing textbook, Wesley and Barczak 2010)
- files: references/plan.md, references/reach.md, kb/ethics.md
- Plan: hook leads with what the player does, paid/earned/owned, date follows the build, long tail and post-mortem; reach: key planning, devlog audience is not the market, answering negative reviews; ethics: honest hype, no invented shortages. Both books low yield.

### C-20261103-4 · 2026-11-03 · books into the reach procedure (0.2.0)
- because: user request (books provided 2026-11-03); notes in ai-docs/reading (Doan, Bacon, Kleon, Vogl)
- files: references/reach.md
- New section on running the game's own community (set it up before linking, rituals, earned roles, health, conflict and burnout), plus outreach and devlog lines, each with a chapter citation.

### C-20261103-3 · 2026-11-03 · trim tried and reverted; trap cases get answer regexes
- because: T-20261103-4
- files: evals/evals.json (SKILL.md unchanged)
- The trim (shorter description, no per-use evergreen.json read, merged closing sections) cut pass from 89% to 61%, so it was reverted. Trap cases now carry `regex on the answer:` lines so `worth --ab` can grade them.

### C-20261102-1 · 2026-11-02 · devlogs: what to post per stage, stock and flow, mailing list (unreleased)
- because: Kleon, Show Your Work! (2014), distilled by everscout-library into the indie-game-marketing beat
- files: references/reach.md
- The devlog step now says what to post at each stage, to capture material while building, to time-box posting, to gather posts onto an owned page and to keep an opt-in mailing list.

### C-20261103-2 · 2026-11-03 · ethics scan: reward named after the review (0.1.1)
- because: found while writing the wiki: "leave a review in exchange for a free key" scanned clean
- files: scripts/mkw.py, tests
- The "reward for a review" rule now also matches the reward named after the word review.

### C-20261103-1 · 2026-11-03 · created (0.1.0)
- because: user request (kickoff 2026-11-02), R-20261103-1 to R-20261103-5
- files: all
- One skill with four procedures (plan, store, trailer, reach), three kb files and kb/communities.json, mkw.py (assets, timeline, wishlists, lint, ethics, communities).
