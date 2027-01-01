---
title: The ethics scan lists refused tactics instead of counting them
date: 2027-01-01
summary: mkw.py ethics tells a planned tactic from one the plan rules out; refusals stay visible on a line of their own
---

# Refused tactics are listed, not counted

AGENTS.md allows no weaker pattern in `mkw.py ethics` without a decision entry. This is one.

**What was wrong.** On 113 plans by other makers the scan raised 65 flags. Read by eye, about three were real. 24 flags came from the words "dark pattern" and its kin, nearly all in lines that refuse them, and 16 from "misleading footage", mostly because people cut trailers. A gate that is wrong 19 times in 20 gets ignored.

**What changed.**

- A tactic behind a refusal in the same sentence (at most five words away), or in a list under a heading such as "What we never do", is printed with its line number and words on a "not counted" line. Nothing disappears: a reader still sees it.
- "cut", "removed" and the like need content behind them (a cut build, gameplay we removed).
- "dark pattern" needs a verb of use. The tactics themselves (confirmshaming, fake timers) stay as they were.
- "making" and "using" several accounts are new.

**What was kept.** Every flagged sentence in the tests, and 22 sentences where a negation stands near a real plan ("No budget for ads, so buy followers").

- A refusal turned round by a second one in front ("cannot ... without"), by a condition behind it ("before launch", "until week 3") or by a word such as "hide", "tell" or "overuse" counts as a plan. In doubt the scan flags.

**Limits.** A refusal in a table cell beside the tactic, and one more than five words away, still count. "Refuse keys to anyone who will not write a positive review" lands on the refusal line.

**Status: accepted.** Reverse it if a real plan hides a tactic behind a "never".
