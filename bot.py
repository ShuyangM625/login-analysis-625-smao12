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
    return lines


def main():
    log, emp = load_data()
    sections = [part1_basic_stats, part2_employee_logins, part3_failure_rates]
    out = [f"# FACTS — ACC {COURSE}, {NETID}", "",
           "_Generated by `bot.py`. Do not edit by hand; re-run `python bot.py`._", ""]
    for section in sections:
        out += section(log, emp) + [""]
    FACTS_PATH.write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {FACTS_PATH.name}")


if __name__ == "__main__":
    main()
