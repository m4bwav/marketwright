# Research: marketwright

Related: [CHANGELOG.md](CHANGELOG.md), [LEARNINGS.md](LEARNINGS.md), [TESTS.md](TESTS.md).

Findings that back [SKILL.md](SKILL.md). Full notes with every URL: the repository's `ai-docs/research/` (2026-11-02 survey and its four parts). Protocol: MAINTENANCE.md.

Topic: honest indie game marketing: Steam store pages, wishlists and festivals, trailers, press and creator outreach, communities and their self-promotion rules, Roblox discovery, and the platform rules and law on reviews, endorsements and AI disclosure. Tier `fast`. Last refresh 2026-11-03; next due 2026-11-24.

## Current understanding

- R-20261218-1 (subject, Valve; 2026-12-18): Next Fest February 2027 cancelled (Steamworks blog 2026-11-30; partner.steamgames.com/doc/marketing/upcoming_events/nextfest/feb_2027 reads "has been cancelled"; registered games may enter June). June 2027 (nextfest/june_2027): registration Apr 25, Press Preview review May 10, all items May 24, Press Preview Jun 3, fest Jun 14-21; October 2027 planned. kb/steam.md had the January deadlines as live advice. Practice: GameDiscoverCo conversion median unchanged (newsletter.gamediscover.co/p/the-state-of-steam-wishlist-conversions). Regulators: no FTC or CMA action found since 2026-11-03; the CMA's September 2026 update not located. Tooling and testing: nothing new. Magnitude 0.6 · applied: C-20261218-1.
- R-20261103-1 (subject, Valve): asset sizes changed August 2024; capsule text rules since 2022; Next Fest one per game with 5- and 3-week demo deadlines; 30-day discount cooldown; AI disclosure narrowed to content players consume (January 2026 per press; Valve's page has no date). Magnitude: baseline.
- R-20261103-2 (practice, data): wishlists are worth about half what they were (0.45 to 0.22 first-month sales per wishlist, 2020-22 against 2023-25); Popular Upcoming bar rose to about 100,000 in June 2026; Next Fest medians by size. Baseline.
- R-20261103-3 (subject, ethics and law): Steam review and key rules; FTC 16 CFR 465 (in force 2024-10-21); UK DMCC fake review ban (2025-04-06); ASA/CAP influencer guidance updated October 2026; sourced backlash cases. Baseline.
- R-20261103-4 (tooling): no existing skill, plugin or MCP server covers honest indie marketing with community rules; closest are coreyhaines31/marketingskills (general), a game-marketer skill (claudskills.com), steam-publisher, and Steam and Reddit MCP servers (Reddit ones need API access). Confidence: medium (aggregator pages).
- R-20261103-5 (practice, communities): 31 subreddits probed alive or dead by RSS on 2026-11-03 (r/deckbuildinggames and r/platformers dead); rules pages not readable by fetch. Stored in kb/communities.json.
- R-20261113-1 (practice, book): Hill-Whittall, Indie Game Developer Handbook (2015), chs. 2-4: re-contact reviewers after a fix, no licensed trailer music, an unsure date is a risk, short About bullets and press headlines near 70 characters. Book rules, unverified; 2015 store details dated.
- R-20270102-1 (practice, book and later tests): Goldstein, Martin and Cialdini, *Yes!* (2008), 50 short persuasion studies. 44 of its sources looked up in the FORRT replication database (1 in it: the mimicry study, mixed) and the main ones in meta-analyses and repeats: kb/wording.md holds what stood and what did not, with the DOIs; all but the shop tests (Browne and Swarbrick Jones 2017) read as abstracts. Nothing in it was measured on a Steam page. Left out: names and looks that resemble the reader's, favours before an ask, labels ("you are a generous person"): they work by not being noticed.
- Linked everscout beat `indie-game-marketing` (created 2026-11-03): its notes are leads only.

## Open questions

- Exact short description limit (Steamworks still says only "a few hundred characters", 2026-11-03); June 2027 Next Fest deadlines answered 2026-12-18 (February 2027 cancelled); how the AI disclosure renders; Discovery Queue and Upcoming mechanics.
- Gamalytic and VG Insights; Valve Dev Days talks; GDC 2026 Vault.
- Woovit status; Lurkit and Keymailer prices from their own pages; TikTok, Bluesky, Discord and X manipulation and paid-label rules; fake scarcity rulings.
- Every subreddit rule read in a browser (the Chrome extension blocks reddit.com; needs Mark or another route).

## Search plan

- Subject: `site:partner.steamgames.com/doc` store assets, Next Fest, discounts, content survey; Steamworks group news; FTC, CMA, ASA news on reviews and influencers.
- Practice: howtomarketagame.com newest posts; GameDiscoverCo newsletter; "Next Fest" postmortem <month year>; the beat's notes.
- Tooling: `path:SKILL.md "steam" marketing` on GitHub; registry.modelcontextprotocol.io search steam, reddit.
- Testing: how store page reviews and launch plans are judged (Zukowski's page critiques, GDC "Critique My Page").
