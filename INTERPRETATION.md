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

[Your answer and reasoning.]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

[What did you expect, and what did the bot compute?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 6 — Travel distance

Your threshold and what the bot flagged:

[What threshold or rule did you use, and how many pairs did it flag?]

The agent's take:
- Agent's answer: [paste it]
- Do you agree? [yes/no, and why or why not]

## Part 7 — What we found on our own

[What did you look for? What (if anything) did you find? Do you think it's worth escalating? What's one additional check that would help you decide?]
