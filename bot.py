COURSE = "625"
NETID = "smao12"

from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # render charts to files; no display needed
import matplotlib.pyplot as plt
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


def main():
    log, emp = load_data()
    sections = [part1_basic_stats, part2_employee_logins, part3_failure_rates,
                part4_access_exceptions, part5_missing_entries]
    out = [f"# FACTS — ACC {COURSE}, {NETID}", "",
           "_Generated by `bot.py`. Do not edit by hand; re-run `python bot.py`._", ""]
    for section in sections:
        out += section(log, emp) + [""]
    FACTS_PATH.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
