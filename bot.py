COURSE = "625"
NETID = "smao12"

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # render charts to files; no display needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
LOG_PATH = ROOT / "data" / "login_log.csv.gz"
EMP_PATH = ROOT / "data" / "employee_data.csv"
FACTS_PATH = ROOT / "FACTS.md"
CHART_DIR = ROOT / "charts"

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_data():
    """Read both files as text so nothing is silently coerced, then parse dates explicitly."""
    log = pd.read_csv(LOG_PATH, dtype=str, keep_default_na=False)
    log["Date"] = pd.to_datetime(log["Date"], format="%Y-%m-%d")
    emp = pd.read_csv(EMP_PATH, dtype=str, keep_default_na=False)
    return log, emp


def part1_basic_stats(log, emp):
    """Total attempts, failure rate, attempts by weekday (with chart), and
    average attempts per employee per active day. Returns Markdown lines."""
    lines = ["## Basic login statistics", ""]

    # a. Total login attempts: every row is one attempt.
    total = len(log)
    lines.append(f"- **Total login attempts:** {total:,}")

    # b. Failure rate: Failure rows / all rows.
    failures = int((log["LoginSuccess"] == "Failure").sum())
    fail_pct = round(failures / total * 100, 2)
    lines.append(f"- **Failed attempts:** {failures:,} of {total:,} = **{fail_pct:.2f}%**")

    # c. Attempts by day of week, Monday-Sunday order.
    by_day = log["Date"].dt.day_name().value_counts().reindex(WEEKDAYS, fill_value=0)
    lines += ["", "### Login attempts by day of week", "",
              "| Day | Attempts |", "|---|---:|"]
    lines += [f"| {day} | {n:,} |" for day, n in by_day.items()]

    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "logins_by_weekday.png"
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(by_day.index, by_day.values, color="#4C72B0")
    ax.set_title("Login attempts by day of week")
    ax.set_ylabel("Login attempts")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    lines += ["", f"![Login attempts by day of week]({chart_path.relative_to(ROOT).as_posix()})"]

    # d. Average attempts per employee per active day.
    #    Active day = a (UserName, Date) pair with at least one attempt.
    #    Only usernames in employee_data.csv count (excludes e.g. "Admin").
    emp_log = log[log["UserName"].isin(emp["UserName"])]
    active_days = emp_log.groupby(["UserName", "Date"]).ngroups
    avg_per_active_day = round(len(emp_log) / active_days, 2)
    lines += [
        "",
        f"- **Average login attempts per employee per active day:** {avg_per_active_day:.2f}",
        f"  - = {len(emp_log):,} employee attempts / {active_days:,} employee-active-days",
        "  - An active day is a date on which that employee made at least one attempt "
        "(success or failure). Non-employee usernames are excluded.",
    ]
    return lines


def part2_employee_logins(log, emp):
    """One row per employee with total successful and failed logins.
    Left join from employees so employees with no logins are kept (counts = 0).
    Only the count columns are filled; any other missing value stays null."""
    counts = (
        log.groupby(["UserName", "LoginSuccess"]).size()
        .unstack(fill_value=0)
        .reindex(columns=["Success", "Failure"], fill_value=0)
        .rename(columns={"Success": "SuccessfulLogins", "Failure": "FailedLogins"})
    )

    first = emp["FirstName"].replace("", pd.NA)
    last = emp["LastName"].replace("", pd.NA)
    names = emp[["UserName"]].assign(EmployeeName=first + " " + last)  # NA if either part missing

    result = names.merge(counts, left_on="UserName", right_index=True, how="left")
    no_logins = int(result["SuccessfulLogins"].isna().sum())
    # A count over zero log rows is 0 - not an unknown value - so fill only these two columns.
    result[["SuccessfulLogins", "FailedLogins"]] = (
        result[["SuccessfulLogins", "FailedLogins"]].fillna(0).astype(int)
    )
    result = result.sort_values(["SuccessfulLogins", "UserName"],
                                ascending=[False, True]).reset_index(drop=True)

    out_path = ROOT / "employee_logins.csv"
    result.to_csv(out_path, index=False)  # NA is written as an empty cell

    return [
        "## Employee login totals", "",
        f"- **`{out_path.name}` row count:** {len(result):,} (one row per employee in `employee_data.csv`)",
        f"  - Employees with at least one login: {len(result) - no_logins:,}",
        f"  - Employees with no logins in the log (counts shown as 0): {no_logins:,}",
        "  - Non-employee usernames in the log (e.g. `Admin`) are not included.",
        "  - Sorted by SuccessfulLogins descending, ties broken by UserName.",
    ]


def part3_failure_rates(log, emp):
    """Failure rate for every username in the log (employee or not)."""
    rates = (
        log.groupby("UserName")["LoginSuccess"]
        .agg(TotalAttempts="size", FailedLogins=lambda s: int((s == "Failure").sum()))
        .reset_index()
    )
    rates["FailureRatePct"] = (rates["FailedLogins"] / rates["TotalAttempts"] * 100).round(2)
    rates["IsEmployee"] = rates["UserName"].isin(emp["UserName"])
    rates = rates.sort_values(["FailureRatePct", "TotalAttempts", "UserName"],
                              ascending=[False, False, True]).reset_index(drop=True)

    out_path = ROOT / "username_failure_rates.csv"
    rates.to_csv(out_path, index=False)

    lines = ["## Failure rate by username", "",
             f"- Usernames in the log: {len(rates):,} "
             f"({int(rates['IsEmployee'].sum()):,} employees, {int((~rates['IsEmployee']).sum()):,} non-employee)",
             f"- Full list: `{out_path.name}`", "",
             "### Top 15", "",
             "| # | UserName | Employee? | Total attempts | Failed | Failure rate |",
             "|---:|---|:-:|---:|---:|---:|"]
    for i, r in rates.head(15).iterrows():
        lines.append(f"| {i + 1} | {r.UserName} | {'Yes' if r.IsEmployee else 'No'} | "
                     f"{r.TotalAttempts:,} | {r.FailedLogins:,} | {r.FailureRatePct:.2f}% |")

    chart_path, fence, flagged = failure_rate_chart(rates)
    lines += ["", f"![Top usernames by failure rate]({chart_path.relative_to(ROOT).as_posix()})", "",
              f"- Highlighted: failure rate above the extreme-outlier fence "
              f"(Q3 + 3×IQR = {fence:.2f}%): {', '.join(flagged)}"]
    return lines


def failure_rate_chart(rates, top_n=20):
    """Horizontal bar chart of the top-N failure rates. Bars above the Tukey
    extreme-outlier fence (Q3 + 3*IQR over all usernames) are highlighted."""
    accent, muted, ink, ink2 = "#e0531f", "#c4c4c4", "#191919", "#666666"
    median = rates["FailureRatePct"].median()
    q1, q3 = rates["FailureRatePct"].quantile([0.25, 0.75])
    fence = q3 + 3 * (q3 - q1)
    top = rates.head(top_n).iloc[::-1]  # reversed so rank 1 is drawn at the top
    is_outlier = top["FailureRatePct"] > fence

    fig, ax = plt.subplots(figsize=(9, 7))
    ax.barh(top["UserName"], top["FailureRatePct"],
            color=[accent if f else muted for f in is_outlier], height=0.7)
    for y, (_, r) in enumerate(top.iterrows()):
        if r.FailureRatePct > fence:
            who = "employee" if r.IsEmployee else "non-employee"
            ax.text(r.FailureRatePct + 1, y,
                    f"{r.FailureRatePct:.1f}%  ({r.FailedLogins:,} of {r.TotalAttempts:,}, {who})",
                    va="center", fontsize=9, color=ink)
    ax.axvline(median, color=ink2, lw=1, zorder=0,
               label=f"median, all {len(rates)} usernames ({median:.1f}%)")
    ax.axvline(fence, color=ink2, lw=1, ls="--", zorder=0,
               label=f"outlier fence, Q3+3×IQR ({fence:.1f}%)")
    ax.legend(loc="center right", frameon=False, fontsize=9, labelcolor=ink2)
    ax.set_xlim(0, 130)
    ax.set_xticks(range(0, 101, 20))
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter())
    ax.set_xlabel("Failure rate (failed ÷ total attempts)", color=ink2)
    ax.set_title(f"Top {top_n} usernames by login failure rate", loc="left", fontsize=13, color=ink)
    ax.tick_params(colors=ink2, labelsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(muted)
    fig.tight_layout()

    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "failure_rate_top_usernames.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    flagged = list(top.loc[is_outlier, "UserName"][::-1])
    return chart_path, fence, flagged


AS_OF = pd.Timestamp("2022-12-01")


def part4_access_exceptions(log, emp):
    """Post-termination logins, inactive current employees, non-employee attempts."""
    emp = emp.assign(
        EmployeeName=emp["FirstName"].replace("", pd.NA) + " " + emp["LastName"].replace("", pd.NA),
        EndDateParsed=pd.to_datetime(emp["EndDate"].replace("", None), format="%m/%d/%Y"),
    )
    lines = []

    # 1. Logins 1+ days after termination. Blank EndDate stays null and is excluded.
    joined = log.merge(emp[["UserName", "EmployeeName", "EndDateParsed"]], on="UserName", how="inner")
    after = joined[joined["EndDateParsed"].notna()
                   & ((joined["Date"] - joined["EndDateParsed"]).dt.days >= 1)].copy()
    after["LogEntry"] = after["LogEntry"].astype(int)
    post = pd.DataFrame({
        "LogEntry": after["LogEntry"],
        "EmployeeName": after["EmployeeName"],
        "EndDate": after["EndDateParsed"].dt.strftime("%Y-%m-%d"),
        "LoginDate": after["Date"].dt.strftime("%Y-%m-%d"),
        "LoginSuccess": after["LoginSuccess"],
    }).sort_values("LogEntry")
    post.to_csv(ROOT / "post_termination_logins.csv", index=False)
    summary = (after.groupby(["UserName", "EmployeeName", "EndDateParsed"])
               .agg(Logins=("LogEntry", "size"),
                    Successes=("LoginSuccess", lambda s: int((s == "Success").sum())),
                    First=("Date", "min"), Last=("Date", "max"))
               .reset_index().sort_values("Logins", ascending=False))
    lines += ["## Logins after termination", "",
              f"- Logins dated 1+ days after the employee's EndDate: **{len(post):,}** "
              f"from **{len(summary)}** employees (full list: `post_termination_logins.csv`)", "",
              "| UserName | Employee | EndDate | Logins after | Succeeded | First | Last |",
              "|---|---|---|---:|---:|---|---|"]
    lines += [f"| {r.UserName} | {r.EmployeeName} | {r.EndDateParsed:%Y-%m-%d} | {r.Logins:,} | "
              f"{r.Successes:,} | {r.First:%Y-%m-%d} | {r.Last:%Y-%m-%d} |" for r in summary.itertuples()]

    # 2. Current employees (blank EndDate) with 1+ login, last login 30+ days before AS_OF.
    current = emp.loc[emp["EndDateParsed"].isna(), "UserName"]
    last = log[log["UserName"].isin(current)].groupby("UserName")["Date"].max()
    inactive = pd.DataFrame({"UserName": last.index,
                             "LastLoginDate": last.values,
                             "TimeToLogin": (AS_OF - last).dt.days.values})
    inactive = (inactive[inactive["TimeToLogin"] >= 30]
                .sort_values(["TimeToLogin", "UserName"], ascending=[False, True]))
    inactive["LastLoginDate"] = inactive["LastLoginDate"].dt.strftime("%Y-%m-%d")
    inactive.to_csv(ROOT / "inactive_employees.csv", index=False)
    lines += ["", "## Inactive current employees (30+ days)", "",
              f"- As of {AS_OF:%Y-%m-%d}; current = blank EndDate; only employees with at least one login. "
              f"Found: **{len(inactive)}**", "",
              "| UserName | LastLoginDate | TimeToLogin (days) |", "|---|---|---:|"]
    lines += [f"| {r.UserName} | {r.LastLoginDate} | {r.TimeToLogin} |" for r in inactive.itertuples()]

    # 3. Attempts whose username is not in the employee file.
    non_emp = log[~log["UserName"].isin(emp["UserName"])]
    ok = int((non_emp["LoginSuccess"] == "Success").sum())
    bad = int((non_emp["LoginSuccess"] == "Failure").sum())
    by_country = non_emp.loc[non_emp["LoginSuccess"] == "Failure", "Country"].value_counts()
    lines += ["", "## Non-employee login attempts", "",
              f"- Attempts with no matching employee: **{len(non_emp):,}** "
              f"(usernames: {', '.join(sorted(non_emp['UserName'].unique()))})",
              f"- Succeeded: **{ok:,}** · Failed: **{bad:,}**", "",
              "| Country | Failed attempts |", "|---|---:|"]
    lines += [f"| {c} | {n:,} |" for c, n in by_country.items()]
    return lines


def part5_missing_entries(log, emp):
    """LogEntry should rise by exactly 1. List every missing number, summarise the
    gaps by date, and test which usernames have no rows on any gap date."""
    ids = log["LogEntry"].astype(int)
    present = set(ids)
    missing = [n for n in range(ids.min(), ids.max() + 1) if n not in present]
    pd.DataFrame({"LogEntry": missing}).to_csv(ROOT / "missing_log_entries.csv", index=False)

    # Date of each gap = date of the last logged entry before it.
    ordered = log.assign(N=ids).sort_values("N").reset_index(drop=True)
    step = ordered["N"].diff()
    gap_rows = ordered[step > 1]
    prev = ordered.loc[gap_rows.index - 1]
    gaps = pd.DataFrame({"Date": prev["Date"].values,
                         "PrevTime": prev["LoginTime"].values,
                         "Missing": (step[step > 1] - 1).astype(int).values})
    by_date = (gaps.groupby("Date")
               .agg(Gaps=("Missing", "size"), Missing=("Missing", "sum"), FirstGapAfter=("PrevTime", "min"))
               .reset_index())
    sizes = gaps["Missing"].value_counts().sort_index()

    # Which usernames, otherwise active, have zero rows on every gap date?
    gap_dates = set(by_date["Date"])
    on_gap = set(log.loc[log["Date"].isin(gap_dates), "UserName"])
    off_days = log[~log["Date"].isin(gap_dates)]
    n_off = off_days["Date"].nunique()
    active = off_days.groupby("UserName")["Date"].nunique()
    absent = active[~active.index.isin(on_gap)].sort_values(ascending=False)

    lines = ["## Missing LogEntry numbers", "",
             f"- Range {ids.min():,}–{ids.max():,}; expected {ids.max() - ids.min() + 1:,}, "
             f"present {len(present):,}",
             f"- **Missing: {len(missing):,}** in {len(gaps):,} gaps "
             f"({', '.join(f'{n} of size {s}' for s, n in sizes.items())}); full list: `missing_log_entries.csv`",
             f"- Gaps fall on **{len(by_date)} dates**:", "",
             "| Date | Day | Gaps | Missing | First gap after |", "|---|---|---:|---:|---|"]
    lines += [f"| {r.Date:%Y-%m-%d} | {r.Date:%a} | {r.Gaps} | {r.Missing} | {r.FirstGapAfter} |"
              for r in by_date.itertuples()]
    lines += ["", "### Usernames with no log rows on any gap date", "",
              f"(Share of the {n_off} non-gap dates each was active; chance = (1 − share)^{len(by_date)}.)", "",
              "| UserName | Active non-gap days | Share | Chance of missing all gap dates |",
              "|---|---:|---:|---:|"]
    for user, days in absent.items():
        share = days / n_off
        lines.append(f"| {user} | {days} | {share:.1%} | {(1 - share) ** len(by_date):.2e} |")
        u = log[log["UserName"] == user]
        if days >= 30:  # profile regularly-active candidates only
            daily = u.groupby("Date")["LoginTime"].agg(["min", "size"])
            median_first = daily["min"].sort_values().iloc[len(daily) // 2]  # HH:MM:SS strings sort correctly
            lines.append(f"|  ↳ typical first login {median_first}, "
                         f"{daily['size'].mean():.1f} attempts/active day "
                         f"(× {len(by_date)} ≈ {daily['size'].mean() * len(by_date):,.0f}) | | | |")
    return lines


HOLIDAYS = {
    "Memorial Day": "2022-05-30",
    "Independence Day": "2022-07-04",
    "Labor Day": "2022-09-05",
    "Thanksgiving": "2022-11-24",
}


def part6_holidays(log, emp):
    """Compare each holiday with the average of every non-holiday day in the log
    that falls on the same weekday (all Mondays / all Thursdays)."""
    holiday_dates = {name: pd.Timestamp(d) for name, d in HOLIDAYS.items()}
    daily = log.groupby("Date").agg(
        Attempts=("LogEntry", "size"),
        Successful=("LoginSuccess", lambda s: int((s == "Success").sum())),
        Users=("UserName", "nunique"),
    )
    daily["Weekday"] = daily.index.dayofweek
    normal = daily[~daily.index.isin(list(holiday_dates.values()))]
    sunday_mean = normal.loc[normal["Weekday"] == 6, "Attempts"].mean()

    rows = []
    for name, day in holiday_dates.items():
        base = normal[normal["Weekday"] == day.dayofweek]
        actual = daily.loc[day]
        on_day = log[log["Date"] == day]
        top_user, top_n = on_day["UserName"].value_counts().index[0], on_day["UserName"].value_counts().iloc[0]
        top_rows = on_day[on_day["UserName"] == top_user]
        rows.append({
            "Holiday": name,
            "Date": f"{day:%Y-%m-%d}",
            "Weekday": f"{day:%A}",
            "ActualAttempts": int(actual["Attempts"]),
            "ActualSuccessful": int(actual["Successful"]),
            "ActualUsers": int(actual["Users"]),
            "BaselineDays": len(base),
            "BaselineMeanAttempts": round(base["Attempts"].mean(), 1),
            "BaselineMinAttempts": int(base["Attempts"].min()),
            "BaselineMaxAttempts": int(base["Attempts"].max()),
            "BaselineMeanSuccessful": round(base["Successful"].mean(), 1),
            "BaselineMeanUsers": round(base["Users"].mean(), 1),
            "AttemptsPctOfBaseline": round(actual["Attempts"] / base["Attempts"].mean() * 100, 1),
            "SuccessfulPctOfBaseline": round(actual["Successful"] / base["Successful"].mean() * 100, 1),
            "SundayMeanAttempts": round(sunday_mean, 1),
            "TopUser": top_user,
            "TopUserAttempts": int(top_n),
            "TopUserFailed": int((top_rows["LoginSuccess"] == "Failure").sum()),
            "TopUserMainCountry": top_rows["Country"].value_counts().index[0],
            "AttemptsExcludingTopUser": int(actual["Attempts"] - top_n),
        })
    summary = pd.DataFrame(rows)
    summary.to_csv(ROOT / "holiday_summary.csv", index=False)
    chart_path = holiday_chart(summary)

    lines = ["## Holidays", "",
             "- Baseline: mean of every non-holiday day in the log on the same weekday "
             "(Mondays for three holidays, Thursdays for Thanksgiving). Full table: `holiday_summary.csv`",
             f"- For reference, an average Sunday has {sunday_mean:,.0f} attempts.", "",
             "| Holiday | Date | Attempts | Baseline (same weekday) | % of baseline | Successful | "
             "Baseline successful | Users | Largest single user |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|"]
    for r in summary.itertuples():
        lines.append(
            f"| {r.Holiday} | {r.Date} ({r.Weekday[:3]}) | {r.ActualAttempts:,} | {r.BaselineMeanAttempts:,.0f} "
            f"(n={r.BaselineDays}, {r.BaselineMinAttempts:,}–{r.BaselineMaxAttempts:,}) | {r.AttemptsPctOfBaseline}% | "
            f"{r.ActualSuccessful:,} | {r.BaselineMeanSuccessful:,.0f} | {r.ActualUsers} | "
            f"{r.TopUser}: {r.TopUserAttempts:,} ({r.TopUserFailed:,} failed, {r.TopUserMainCountry}) |")
    lines += ["", f"![Holiday logins vs same-weekday baseline]({chart_path.relative_to(ROOT).as_posix()})"]
    return lines


def holiday_chart(summary):
    """Grouped bars per holiday: same-weekday baseline vs actual. The actual bar is
    split so a single user who dominates a holiday is visible as its own segment."""
    base_c, actual_c, spike_c, ink, ink2, grid = "#c4c4c4", "#257de0", "#e0531f", "#191919", "#666666", "#e6e6e6"
    x = range(len(summary))
    w = 0.38
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar([i - w / 2 for i in x], summary["BaselineMeanAttempts"], w,
           color=base_c, label="Baseline: average same weekday")
    # A user is called out separately when they make up over half of that holiday's attempts.
    dominant = summary["TopUserAttempts"] > summary["ActualAttempts"] / 2
    rest = summary["ActualAttempts"].where(~dominant, summary["AttemptsExcludingTopUser"])
    ax.bar([i + w / 2 for i in x], rest, w, color=actual_c, label="Actual attempts on the holiday")
    spike = summary["TopUserAttempts"].where(dominant, 0)
    if dominant.any():
        who = summary.loc[dominant].iloc[0]
        ax.bar([i + w / 2 for i in x], spike, w, bottom=rest, color=spike_c,
               edgecolor="white", linewidth=2,
               label=f"…of which {who.TopUser}: {who.TopUserAttempts:,} ({who.TopUserFailed:,} failed, mostly {who.TopUserMainCountry})")
    for i, r in summary.iterrows():
        ax.text(i - w / 2, r.BaselineMeanAttempts + 120, f"{r.BaselineMeanAttempts:,.0f}",
                ha="center", fontsize=9, color=ink2)
        ax.text(i + w / 2, r.ActualAttempts + 120, f"{r.ActualAttempts:,}", ha="center", fontsize=9, color=ink)
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"{r.Holiday}\n{r.Date} ({r.Weekday[:3]})" for r in summary.itertuples()], fontsize=9)
    ax.set_ylabel("Login attempts", color=ink2)
    ax.set_ylim(0, summary[["BaselineMeanAttempts", "ActualAttempts"]].max().max() * 1.25)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title("Holiday login attempts vs. same-weekday baseline", loc="left", fontsize=13, color=ink)
    ax.legend(loc="upper right", frameon=False, fontsize=9, labelcolor=ink2)
    ax.grid(axis="y", color=grid, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=ink2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(base_c)
    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "holiday_logins_vs_baseline.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    return chart_path


MIN_MILES = 100     # below this, treat a location change as geolocation noise
MAX_GROUND_MPH = 65  # faster than this between logins means the trip couldn't be driven


def travel_chart(pairs, flags):
    """Log-log scatter of hours between consecutive U.S. logins vs distance, for every
    pair >= MIN_MILES apart. Diagonal lines are constant speeds, so the band above the
    driving-speed line is where a trip would need a flight."""
    accent, muted, ink, ink2, grid = "#e0531f", "#9c9c9c", "#191919", "#666666", "#e6e6e6"
    moved = pairs[pairs["DistanceMiles"] >= MIN_MILES]
    flagged = moved.index.isin(flags.index)
    flagged_users = set(flags["UserName"])
    # Same user's long trips on the flagged route that were slow enough to pass the rule.
    route_min = flags["DistanceMiles"].min() * 0.9 if len(flags) else np.inf
    same_route = (~flagged & moved["UserName"].isin(flagged_users)
                  & (moved["DistanceMiles"] >= route_min))
    other = ~flagged & ~same_route

    fig, ax = plt.subplots(figsize=(9, 6))
    x_lo, x_hi = 2, moved["HoursBetween"].max() * 1.3
    ax.fill_between([x_lo, x_hi], [MAX_GROUND_MPH * x_lo, MAX_GROUND_MPH * x_hi], 5000,
                    color=accent, alpha=0.06, lw=0, zorder=0)
    for mph, style, label in [(MAX_GROUND_MPH, "--", f"{MAX_GROUND_MPH} mph: fastest drivable"),
                              (500, ":", "500 mph: commercial jet")]:
        ax.plot([x_lo, x_hi], [mph * x_lo, mph * x_hi], color=ink2, lw=1, ls=style, zorder=1)
        x_lab = 2500 / mph if mph * x_hi > 2500 else x_hi / 1.6
        ax.text(x_lab, mph * x_lab * 1.08, label, color=ink2, fontsize=8, rotation=0, ha="right", va="bottom")
    ax.axhline(MIN_MILES, color=ink2, lw=1, ls="-.", zorder=1,
               label=f"{MIN_MILES} mi: smaller moves treated as location noise")

    ax.scatter(moved.loc[other, "HoursBetween"], moved.loc[other, "DistanceMiles"], s=14,
               color=muted, alpha=0.5, lw=0, label=f"Other pairs ≥ {MIN_MILES} mi apart ({int(other.sum()):,})", zorder=2)
    ax.scatter(moved.loc[same_route, "HoursBetween"], moved.loc[same_route, "DistanceMiles"], s=30,
               facecolors="none", edgecolors=accent, lw=1.2,
               label=f"Same user & route, not flagged ({int(same_route.sum())})", zorder=3)
    ax.scatter(moved.loc[flagged, "HoursBetween"], moved.loc[flagged, "DistanceMiles"], s=30,
               color=accent, edgecolors="white", lw=0.8,
               label=f"Flagged: {', '.join(sorted(flagged_users))} ({int(flagged.sum())})", zorder=4)

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(MIN_MILES * 0.8, 3000)
    tick = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")
    ax.xaxis.set_major_formatter(tick)
    ax.yaxis.set_major_formatter(tick)
    ax.set_xticks([t for t in [2, 4, 8, 12, 24, 48, 96, 168, 336] if t <= x_hi])
    ax.set_yticks([100, 200, 500, 1000, 2000])
    ax.minorticks_off()
    ax.set_xlabel("Hours since the user's previous U.S. login (log scale)", color=ink2)
    ax.set_ylabel("Distance from previous login, miles (log scale)", color=ink2)
    ax.set_title("Consecutive U.S. logins: distance vs. time between them", loc="left", fontsize=13, color=ink)
    ax.legend(loc="center right", bbox_to_anchor=(1.0, 0.62), frameon=True, facecolor="white", edgecolor="white", framealpha=0.9, fontsize=9, labelcolor=ink2)
    ax.grid(color=grid, lw=1, zorder=0)
    ax.tick_params(colors=ink2, labelsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(muted)
    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "travel_distance_vs_time.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    return chart_path


def part7_travel(log, emp):
    """US logins only: for each user's consecutive attempts, distance, elapsed time
    and implied speed. Flag pairs >= MIN_MILES apart needing > MAX_GROUND_MPH."""
    us = log[log["Country"] == "United States"].copy()
    us["Timestamp"] = us["Date"] + pd.to_timedelta(us["LoginTime"])
    us["Lat"] = us["Latitude"].astype(float)
    us["Lon"] = us["Longitude"].astype(float)
    us["N"] = us["LogEntry"].astype(int)
    us = us.sort_values(["UserName", "Timestamp", "N"])

    cols = ["LogEntry", "Timestamp", "State", "IPAddress", "Lat", "Lon", "LoginSuccess"]
    prev = us.groupby("UserName")[cols].shift()
    pairs = us.join(prev.add_prefix("Prev")).dropna(subset=["PrevLogEntry"])

    lat1, lon1, lat2, lon2 = (np.radians(pairs[c].astype(float)) for c in ["PrevLat", "PrevLon", "Lat", "Lon"])
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    pairs["DistanceMiles"] = 2 * 3958.8 * np.arcsin(np.sqrt(a))
    pairs["HoursBetween"] = (pairs["Timestamp"] - pairs["PrevTimestamp"]).dt.total_seconds() / 3600
    # Zero elapsed time with real distance = infinite speed (always flagged); leave as null otherwise.
    pairs["ImpliedMPH"] = pairs["DistanceMiles"] / pairs["HoursBetween"].where(pairs["HoursBetween"] > 0)
    pairs["SameDay"] = pairs["Timestamp"].dt.normalize() == pairs["PrevTimestamp"].dt.normalize()

    far = pairs["DistanceMiles"] >= MIN_MILES
    too_fast = (pairs["ImpliedMPH"] > MAX_GROUND_MPH) | (pairs["HoursBetween"] <= 0)
    flags = pairs[far & too_fast]

    names = emp.set_index("UserName")
    out = pd.DataFrame({
        "UserName": flags["UserName"],
        "EmployeeName": flags["UserName"].map(names["FirstName"] + " " + names["LastName"]),  # null if not an employee
        "PrevLogEntry": flags["PrevLogEntry"],
        "PrevDateTime": flags["PrevTimestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "PrevState": flags["PrevState"], "PrevIP": flags["PrevIPAddress"],
        "PrevLat": flags["PrevLat"], "PrevLon": flags["PrevLon"], "PrevLoginSuccess": flags["PrevLoginSuccess"],
        "LogEntry": flags["LogEntry"],
        "DateTime": flags["Timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S"),
        "State": flags["State"], "IP": flags["IPAddress"],
        "Lat": flags["Lat"], "Lon": flags["Lon"], "LoginSuccess": flags["LoginSuccess"],
        "DistanceMiles": flags["DistanceMiles"].round(1),
        "HoursBetween": flags["HoursBetween"].round(2),
        "ImpliedMPH": flags["ImpliedMPH"].round(1),
        "SameDay": flags["SameDay"],
    }).sort_values(["UserName", "PrevDateTime"])
    out.to_csv(ROOT / "distance_flags.csv", index=False)

    moved = pairs[far]
    lines = ["## Travel between consecutive U.S. logins", "",
             f"- U.S. attempts: {len(us):,}; consecutive same-user pairs: {len(pairs):,}",
             f"- Rule: flag if distance ≥ {MIN_MILES} mi **and** implied speed > {MAX_GROUND_MPH} mph "
             "(faster than continuous highway driving, so the trip would require a flight). "
             f"Below {MIN_MILES} mi is treated as geolocation noise "
             f"({(pairs['DistanceMiles'] > 0).sum():,} pairs moved at all; "
             f"{((pairs['DistanceMiles'] > 0) & ~far).sum() / (pairs['DistanceMiles'] > 0).sum():.1%} "
             f"of those moved less than {MIN_MILES} mi).",
             f"- **Flagged pairs: {len(out):,}**; **same day: {int(out['SameDay'].sum()):,}**. "
             "Full list: `distance_flags.csv`",
             f"- Pairs ≥ {MIN_MILES} mi apart: {len(moved):,}; on the same day: {int(moved['SameDay'].sum()):,}; "
             f"fastest implied speed: {moved['ImpliedMPH'].max():,.1f} mph "
             f"(pairs above 500 mph, faster than a commercial jet: {int((moved['ImpliedMPH'] > 500).sum())})", "",
             "| UserName | Flagged pairs | Route (states) | Distance (mi) | Hours between | Implied mph |",
             "|---|---:|---|---|---|---|"]
    for user, f in flags.groupby("UserName"):
        routes = ", ".join(sorted({" ↔ ".join(sorted([a, b])) for a, b in zip(f["PrevState"], f["State"])}))
        lines.append(f"| {user} | {len(f)} | {routes} | {f['DistanceMiles'].min():,.0f}–{f['DistanceMiles'].max():,.0f} "
                     f"| {f['HoursBetween'].min():.1f}–{f['HoursBetween'].max():.1f} "
                     f"| {f['ImpliedMPH'].min():.0f}–{f['ImpliedMPH'].max():.0f} |")
        all_switches = moved[(moved["UserName"] == user)
                             & (moved["DistanceMiles"] >= f["DistanceMiles"].min() * 0.9)]
        lines.append(f"|  ↳ all {len(all_switches)} switches on this route, incl. slower ones "
                     f"(weekends / multi-day gaps) | | | | | |")
    chart_path = travel_chart(pairs, flags)
    lines += ["", f"![Distance vs time between consecutive U.S. logins]({chart_path.relative_to(ROOT).as_posix()})"]
    return lines


START_WINDOW_MIN = 24  # width (minutes) of the window tested for clustered start times


def part8_first_login_times(log, emp):
    """Part 7 exploration: when does each employee's day start? For every
    (employee, date) take the first attempt's minute-of-hour, find the densest
    START_WINDOW_MIN-minute window (wrapping round the hour) and compare its share
    with what evenly spread start times would give. Also checks that LogEntry runs
    unbroken across midnight, i.e. that overnight records are not missing."""
    emp_log = log[log["UserName"].isin(emp["UserName"])]
    first = (emp_log.sort_values(["UserName", "Date", "LoginTime"])
             .groupby(["UserName", "Date"]).head(1).copy())
    first["Minute"] = first["LoginTime"].str[3:5].astype(int)
    by_minute = first["Minute"].value_counts().reindex(range(60), fill_value=0)

    # Densest window of START_WINDOW_MIN consecutive minutes, wrapping past :59.
    window_counts = {s: int(by_minute[[(s + k) % 60 for k in range(START_WINDOW_MIN)]].sum()) for s in range(60)}
    w_start = max(window_counts, key=lambda s: (window_counts[s], -s))
    w_minutes = [(w_start + k) % 60 for k in range(START_WINDOW_MIN)]
    w_end = w_minutes[-1]
    in_window = first["Minute"].isin(w_minutes)
    share = in_window.mean()
    expected = START_WINDOW_MIN / 60

    # Same window applied to every attempt (not just first-of-day).
    all_minutes = emp_log["LoginTime"].str[3:5].astype(int)
    all_in = all_minutes.isin(w_minutes)
    rate_in = all_in.sum() / START_WINDOW_MIN
    rate_out = (~all_in).sum() / (60 - START_WINDOW_MIN)

    # Each employee's earliest-ever login: hour group and minute.
    earliest = emp_log.groupby("UserName")["LoginTime"].min()
    start_hours = earliest.str[:2].value_counts().sort_index()
    earliest_in = earliest.str[3:5].astype(int).isin(w_minutes).sum()
    states = (emp_log.groupby("UserName")["State"].agg(lambda s: s.value_counts().index[0])
              .reindex(earliest.index))
    hour_groups_per_state = pd.crosstab(states, earliest.str[:2])

    # Day-level first attempt (all usernames) and LogEntry continuity across midnight.
    day_first = log.groupby("Date")["LoginTime"].min()
    ordered = log.assign(N=log["LogEntry"].astype(int)).sort_values("N")
    boundary = ordered["Date"] != ordered["Date"].shift()
    jumps = (ordered["N"] - ordered["N"].shift())[boundary].iloc[1:]
    broken = ordered.loc[jumps[jumps > 1].index]

    chart_path = first_login_minute_chart(by_minute, w_minutes, share, expected, len(first))

    lines = ["## Employees' daily first-login times (Part 7 exploration)", "",
             f"- Employee-days analysed: **{len(first):,}** (first attempt of each employee on each date, "
             "success or failure; timestamps carry no time zone)",
             f"- Densest {START_WINDOW_MIN}-minute window of first-login minute: **:{w_start:02d}–:{w_end:02d}** "
             f"past the hour, holding **{share:.1%}** of employee-days "
             f"(evenly spread start times would put {expected:.0%} in any {START_WINDOW_MIN}-minute window); "
             f"outside it: {int((~in_window).sum()):,} employee-days",
             f"- All employee attempts: {rate_in:,.0f} per minute-of-hour inside :{w_start:02d}–:{w_end:02d} vs "
             f"{rate_out:,.0f} outside ({rate_in / rate_out - 1:+.0%})",
             f"- Each employee's earliest-ever login falls in that window for **{earliest_in} of {len(earliest)}** "
             f"employees; most common earliest time: {earliest.value_counts().index[0]} "
             f"({earliest.value_counts().iloc[0]} employees)",
             f"- Earliest attempt of each day (all usernames): median {day_first.sort_values().iloc[len(day_first) // 2]}, "
             f"earliest {day_first.min()}, latest {day_first.max()}",
             f"- LogEntry across midnight: {len(jumps)} day boundaries, {len(broken)} with a gap "
             f"({', '.join(f'{d:%Y-%m-%d}' for d in broken['Date'])}; see missing LogEntry section)", "",
             "### Employees by hour of their earliest-ever login", "",
             "| Hour | " + " | ".join(start_hours.index) + " |",
             "|---|" + "---:|" * len(start_hours),
             "| Employees | " + " | ".join(str(n) for n in start_hours.values) + " |", "",
             "Main states (5+ employees) by earliest-login hour:", "",
             "| State | " + " | ".join(hour_groups_per_state.columns) + " |",
             "|---|" + "---:|" * len(hour_groups_per_state.columns)]
    big = hour_groups_per_state[hour_groups_per_state.sum(axis=1) >= 5]
    lines += [f"| {st} | " + " | ".join(str(v) for v in row) + " |" for st, row in big.iterrows()]
    lines += ["", f"![First-login minute of the hour]({chart_path.relative_to(ROOT).as_posix()})"]
    return lines


def first_login_minute_chart(by_minute, w_minutes, share, expected, n_days):
    """Bar per minute-of-hour (0-59) of each employee's daily first login; bars in the
    densest window highlighted; dashed line = count if start minutes were spread evenly."""
    accent, muted, ink, ink2, grid = "#e0531f", "#c4c4c4", "#191919", "#666666", "#e6e6e6"
    fig, ax = plt.subplots(figsize=(10, 4.8))
    colors = [accent if m in w_minutes else muted for m in by_minute.index]
    ax.bar(by_minute.index, by_minute.values, width=0.8, color=colors)
    even = n_days / 60
    ax.axhline(even, color=ink2, lw=1, ls="--")
    ax.text(30, even * 1.15, f"if start minutes were spread evenly: {even:,.0f} per minute",
            color=ink2, fontsize=9, ha="center", va="bottom")
    ax.text(0.5, 0.75, f"Highlighted :{w_minutes[0]:02d}–:{w_minutes[-1]:02d}: {share:.1%} of employee-days\n"
            f"(even spread would give {expected:.0%})",
            transform=ax.transAxes, ha="center", va="top", fontsize=10, color=ink)
    ax.set_xlim(-0.8, 59.8)
    ax.set_xticks(range(0, 60, 5))
    ax.set_xticklabels([f":{m:02d}" for m in range(0, 60, 5)])
    ax.set_xlabel("Minute past the hour of the employee's first login that day", color=ink2)
    ax.set_ylabel("Employee-days", color=ink2)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.set_title(f"When each employee's day starts: first-login minute ({n_days:,} employee-days)",
                 loc="left", fontsize=13, color=ink)
    ax.grid(axis="y", color=grid, lw=1)
    ax.set_axisbelow(True)
    ax.tick_params(colors=ink2, labelsize=9)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(muted)
    fig.tight_layout()
    CHART_DIR.mkdir(exist_ok=True)
    chart_path = CHART_DIR / "first_login_minute.png"
    fig.savefig(chart_path, dpi=150)
    plt.close(fig)
    return chart_path


def main():
    log, emp = load_data()
    sections = [part1_basic_stats, part2_employee_logins, part3_failure_rates,
                part4_access_exceptions, part5_missing_entries, part6_holidays, part7_travel,
                part8_first_login_times]
    out = [f"# FACTS — ACC {COURSE}, {NETID}", "",
           "_Generated by `bot.py`. Do not edit by hand; re-run `python bot.py`._", ""]
    for section in sections:
        out += section(log, emp) + [""]
    FACTS_PATH.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
