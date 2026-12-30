"""Run with python app.py. Each request calculates one result without saving data."""
import os
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from math import ceil

from flask import Flask, abort, render_template, request
from waitress import serve

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024
VERSION = os.getenv("APP_VERSION", "local")

# Each module starts with an editable example.
EXAMPLES = {
    "marks": {"earned": "425", "total": "500"},
    "attendance": {"attended": "14", "held": "20", "target": "75"},
    "gpa": {"points": ["4", "3.5", "3"], "credits": ["3", "2", "3"]},
    "exam": {"average": "78", "weight": "40", "goal": "80"},
}


def number(value, label, low, high, integer=False):
    try:
        n = Decimal(value)
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"Enter a number for {label}.") from None
    if not n.is_finite() or not low <= n <= high:
        raise ValueError(f"Enter {label} between {low} and {high}.")
    if integer and n != int(n):
        raise ValueError(f"Use a whole number for {label}.")
    if n.as_tuple().exponent < -2:
        raise ValueError(f"Use at most two decimal places for {label}.")
    return int(n) if integer else n


def rounded(value):
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def marks(data):
    total = number(data["total"], "total marks", 1, 100000)
    earned = number(data["earned"], "marks earned", 0, total)
    result = rounded(100 * earned / total)
    return f"{result}%", f"You earned {earned} out of {total} marks.", result


def attendance(data):
    held = number(data["held"], "classes held", 1, 10000, True)
    attended = number(data["attended"], "classes attended", 0, held, True)
    target = number(data["target"], "target percentage", 1, 100, True)
    result = rounded(Decimal(100 * attended) / held)
    gap = target * held - 100 * attended
    if gap <= 0:
        note = f"You meet your {target}% target."
    elif target == 100:
        note = "You have already missed a class. A 100% target is no longer possible."
    else:
        # Solve (attended + x) / (held + x) >= target / 100.
        needed = ceil(gap / (100 - target))
        classes = "class" if needed == 1 else "classes"
        note = f"Attend the next {needed} {classes} in a row to reach {target}%."
    return f"{result}%", note, result


def gpa(data):
    points, credits = data["points"], data["credits"]
    if not 1 <= len(points) == len(credits) <= 12:
        raise ValueError("Enter 1 to 12 courses with grade points and credit hours.")
    weighted, hours = Decimal(0), 0
    for i, (p, c) in enumerate(zip(points, credits), start=1):
        grade = number(p, f"course {i} grade points", 0, 4)
        credit = number(c, f"course {i} credit hours", 1, 30, True)
        weighted += grade * credit
        hours += credit
    result = rounded(weighted / hours)
    return str(result), f"On a 4.00 scale across {hours} credit hours.", result * 25


def exam(data):
    average = number(data["average"], "coursework average", 0, 100)
    weight = number(data["weight"], "exam weight", Decimal("0.01"), 100)
    goal = number(data["goal"], "target grade", 0, 100)

    # Solve average * (100 - weight) + score * weight >= 100 * goal.
    earned = average * (100 - weight)
    gap = 100 * goal - earned
    if gap <= 0:
        return "0.00%", f"Your coursework already covers your {goal}% target.", 0
    if gap > 100 * weight:
        best = (earned / 100 + weight).normalize()
        return "N/A", f"Even a perfect exam gives you {best:f}% overall.", None

    # Round up so the displayed minimum really reaches the requested grade.
    needed = (gap / weight).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return f"{needed}%", f"Score at least {needed}% on the final to reach {goal}% overall.", needed


CALCULATORS = {"marks": marks, "attendance": attendance, "gpa": gpa, "exam": exam}


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.route("/", defaults={"tool": "marks"}, methods=["GET", "POST"])
@app.route("/<tool>", methods=["GET", "POST"])
def calculator(tool):
    if tool not in CALCULATORS:
        abort(404)
    data = EXAMPLES[tool]
    if request.method == "POST":
        data = {key: request.form.getlist(key) if tool == "gpa" else request.form.get(key, "")
                for key in EXAMPLES[tool]}
    try:
        value, note, percent = CALCULATORS[tool](data)
        error = None
    except ValueError as exc:
        value, note, percent, error = None, None, 0, str(exc)
        if tool == "gpa" and not 1 <= len(data["points"]) == len(data["credits"]) <= 12:
            data = EXAMPLES[tool]
    return render_template("index.html", tool=tool, data=data, value=value, note=note,
                           percent=percent, error=error, version=VERSION,
                           example=request.method == "GET"), 400 if error else 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    print(f"CampusCalc {VERSION} | http://127.0.0.1:{port}", flush=True)
    serve(app, host=os.getenv("HOST", "127.0.0.1"), port=port)
