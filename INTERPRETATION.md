# Findings and Interpretation

**Course/NetID:** [fill in, e.g. "ACC 625, jsmith22"]

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

It all works out well because most employees work from Monday to Friday. The amount of logins is quite steady from Monday to Friday but declines greatly over the weekend. Tuesday registers the highest amount of logins while Sunday has the least. The bar graph allows one to easily differentiate between the weekdays and the weekend because instead of analyzing each number separately, one can clearly note the decline in logins at the weekend.

## Part 3 — The failure-rate list

The two usernames that attract attention here are Admin and EJeanneau51. The first one, Admin, has a 100% failure rate in logins as 1,277 login attempts have failed for this username. This raises suspicion as this username cannot be found in the list of employees and there might be an attempt from an unauthorized person to access the system using this username. The second one, EJeanneau51, is an employee but still has a very high failure rate of 82% while the median failure rate is only 18.7%.

**Post-termination logins:** I found 4,595 login attempts associated with five employees after their termination dates, and all five accounts had successful logins. KMathwen54 had the highest number of login attempts, with 3,255 attempts in 2022, even though the employee's termination date was in 2013.

**Inactive accounts (30+ days, not terminated):** As of December 1, 2022, two current employees had not logged into the system for more than 30 days. AFilon70 had been inactive for 107 days, while EJeanneau51 had been inactive for 45 days.

**Non-employee logins:** I found 1,277 login attempts from the username Admin, which does not match any employee in the employee records, and all of these attempts failed. The failed attempts came from 42 countries, with China having the highest number of attempts (220), and none came from the United States.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

My candidate: David Sketch (DSketch54)
I suspect David Sketch because he is the only user with no login records on all 13 dates with missing entries, and his expected number of login attempts is very close to the 439 missing records.

The agent's take:
- Agent's answer: **Justification (two sentences):** Across all 13 dates with gaps, David Sketch (DSketch54) is the only user with zero login records, and his expected login volume, based on his normal activity, is close to the 439 missing records. That pattern points to him as the person whose records are missing, which makes him a lead worth investigating, though it doesn't yet show he deleted them, because someone else could have removed his records or he could simply have been absent.

**Additional test:** Before concluding anything, I'd check the database or log-system audit trail, such as admin or DELETE/TRUNCATE activity and the list of accounts with delete rights, for the 13 dates. The test is whether DSketch54 (or an account he controls) had delete permission and actually issued the deletions. If he lacked access, or someone else's account ran the deletions, the hypothesis fails. If he had access and the timestamps line up, the case is much stronger. Whichever way it goes, I'd also check an independent source (VPN, badge or backup data) to confirm he was active on those dates, which rules out the possibility that he was just away.

I haven't seen the underlying data here, so this rests on the figures you described, and the "expected attempts" number depends on how that estimate was built.
- Do you agree? Yes, I agree. Because the current evidence suggests that the missing records may belong to David Sketch, but it does not prove that he deleted them.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I expected much fewer login attempts than on regular workdays. The bot found that Memorial Day, Labor Day, and Thanksgiving had only about 2% of their normal login attempts. However, Independence Day had 8,533 attempts, which was 105.4% of the baseline. 

The agent's take:
- Agent's answer:
  **Independence Day (2022-07-04) is the outlier.** It recorded 8,533 login attempts, which is 105.4% of the baseline mean of about 8,095. The other three holidays ran at roughly 2% of baseline (164 to 180 attempts), which fits an expectation of far fewer logins.

The extra volume is almost all failures from a single account, not employees working:

  **EJeanneau51 made 8,445 of the 8,533 attempts, and 8,444 of those failed.** Excluding that account leaves 88 attempts, even lower than the other holidays.
  **The account's main country is North Korea.** That is a very unusual origin for a company login, so it needs checking.
  **Only 75 logins succeeded (1.1% of baseline), from 73 users.** The normal holiday pattern of small, ordinary activity held. The spike is one account hammering the system.

What I'd investigate:

1. **What actually happened in those 8,445 attempts.** Look at the timing (a burst or steady rate), the source IPs and whether they changed, the user agents, and which usernames were targeted. A single account failing over and over could be a brute-force or credential-guessing attack. It could also be a misconfigured script or a stale saved password.
2. **Whether EJeanneau51 is a real user and whether the account was compromised.** Check the account's owner, normal location, and role. Check whether any of the 1 successful attempt came from that account, and from where, since a success after thousands of failures would be a serious sign.
3. **Whether the North Korea attribution is trustworthy.** Verify it against the raw IP geolocation. It could be a VPN exit node, a spoofed address or a bad geo-lookup rather than the user's real location.
4. **Whether this ties back to your deletion question.** Check whether 2022-07-04 is one of the 13 dates with missing entries, and whether any records for this account or around this burst were later deleted. A noisy attack day is a plausible reason someone would want entries removed. It would also make you recheck whether DSketch54 is the right suspect.
5. **Whether the lockout controls worked.** Over 8,000 failures on one account should have triggered lockouts or alerts. If it didn't, that is a control gap to report whatever the cause.

One caveat: the baseline uses a Monday-heavy weekday mean of about 8,095, but the Sunday mean is 717. The holidays are all weekdays, so the comparison is reasonable. Still, the roughly 2% figures for the other three holidays show just how far below the weekday baseline a normal holiday sits, which makes the outlier even clearer.
- Do you agree? I agree with the agent because Independence Day had 8,533 login attempts, while the other three holidays had fewer than 200 attempts each.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

I used a threshold of at least 100 miles and a travel speed greater than 65 mph to identify unusual login pairs. The bot flagged 46 pairs, and none of them occurred on the same day. All 46 pairs belonged to the same employee, MPiddlesden66. The account frequently switched between California and Illinois, which are about 1,780 miles apart. The frequent location changes are suspicious and may indicate account sharing or VPN.

The agent's take:
- Agent's answer: The main thing in this file is that all 46 flagged pairs belong to one account, **MPiddlesden66 (Marney Piddlesden)**. Every pair flips between central Illinois and coastal California (about 1,760 to 1,790 miles). All of them span an overnight gap, and none are same-day. In 45 of the 46 pairs, the second login lands between 07:48 and 08:08. That makes the question about the account's overall pattern more than about any single pair.

## What separates "worth investigating" from "explainable"
**Feasibility.** Compare the implied speed to what a person could actually do. A trip near or above airliner speed (about 500 mph) is physically impossible. Here every pair is 74 to 219 mph, so speed alone doesn't rule travel out, and no pair is impossible on its face.
**Known or new location.** A new IP or country that has never appeared for the user is suspicious. Recurring IPs mean stable access points, which looks more like a habit than a compromise. Both states reuse the same IPs here (for example 173.230.116.22 to 24 in California and 73.246.117.19 in Illinois).
**One-off or repeated.** One flagged pair is probably a trip. Dozens of near-identical flips over seven months need a structural explanation, such as shared credentials, a second person or device, or a remote-access setup.
**Success or failure.** A failed login from a known IP that is followed by a success is usually a typo. A new IP with failures followed by a success is the pattern to worry about.
**Location precision.** Many different IPs share exactly the same coordinates (for example 40.13169861, -88.28540039). That means the geolocation is city-level or centroid-level. That can explain a few tens of miles of error, but not 1,780.
**Corroboration.** Check VPN logs, badge or calendar data, and the manager's knowledge of the person's work arrangement.

## Three calls

1. **Row 5: 2022-05-11 14:11 Illinois → 2022-05-12 08:08 California (Failure). Explainable.** The failure came from 68.6.87.232, and the same IP logged in successfully at 19:28 that evening. That is a typo and retry from a known address. The geography is still part of the larger pattern.
2. **Row 10: 2022-06-16 23:46 Illinois → 2022-06-17 07:53 California (Failure), 219.4 mph, the fastest in the file. Investigate.** Covering 1,782 miles in 8.1 hours means leaving shortly after midnight and still being online by 07:53, which is very unlikely for one person. Both IPs are ones the account has used before, so this looks less like an outside attacker. It looks more like shared use of the account or a second access point.
3. **Row 47: 2022-11-23 22:48 California → 2022-11-24 19:14 Illinois (Thanksgiving), 20.4 hours, 87 mph. Explainable.** There was plenty of time for a flight the night before the holiday. It is also the only pair where the second login is not around 07:50, and the Illinois IP (73.246.117.19) is a known one. I'd dismiss it on its own. It looks like all the other flips, though, so the call depends on explaining the account-level pattern.

## What I'd do next

Row 10 and the overall pattern are the reason to escalate. A person flipping coasts about 46 times in 29 weeks, with a login at nearly the same minute each morning in both places, is hard to explain by travel. I'd confirm the person's actual work locations with HR or their manager. I'd also check whether two people share these credentials and whether a remote-desktop or VPN host explains the second location.

This file only holds flagged pairs, so I can't see how often the account logs in without flipping. That rate would show how unusual the flipping is. The timestamps' timezone also isn't stated, and it matters for the 07:50 pattern.
- Do you agree? I agree. Because all 46 flagged pairs belong to the same employee, who frequently switches between Illinois and California.

## Part 7 — What we found on our own

I looked for unusual patterns in employees' daily first-login times. I found that 99.6% occurred between minute 48 of one hour and minute 11 of the next. This unusual pattern is worth investigating because it may affect data reliability. I would check whether the timestamps reflect actual login times or an automated process.
