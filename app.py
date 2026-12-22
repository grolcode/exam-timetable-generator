import base64
import csv
import io
import os
import tempfile
from datetime import date, timedelta

from flask import Flask, render_template_string, request

from timetable import build_graph, colour_graph, count_clashes

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024  # 1 MB upload limit
BASE = os.path.dirname(os.path.abspath(__file__))
TIMES = ["9am - 12pm", "1pm - 4pm", "5pm - 8pm"]
VENUES = [("GB 203", 40), ("MAMPHEY HALL", 80), ("GB 301", 90)]  # smallest first


def load_details():
    with open(os.path.join(BASE, "courses.csv"), newline="") as f:
        return {row["course_code"]: row for row in csv.DictReader(f)}


def class_sizes(path):
    members = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            members.setdefault(row["course"].strip(), set()).add(row["student_id"].strip())
    return {course: len(ids) for course, ids in members.items()}


def exam_dates(start, count):
    """Weekdays only, beginning at the start date."""
    days, day = [], start
    while len(days) < count:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def space_out(graph, slots):
    """Give each colour group a session so no student has two exams in a day."""
    sessions = {}
    for turn, colour in enumerate(sorted(set(slots.values()))):
        group = [c for c in slots if slots[c] == colour]
        busy_days = {sessions[n] // len(TIMES) for c in group
                     for n in graph[c] if n in sessions}
        used = set(sessions.values())
        # Rotate the preferred time: morning, afternoon, evening
        order = [(turn + i) % len(TIMES) for i in range(len(TIMES))]
        day, number = 0, None
        while number is None:
            if day not in busy_days:
                number = next((day * len(TIMES) + t for t in order
                               if day * len(TIMES) + t not in used), None)
            day += 1
        for course in group:
            sessions[course] = number
    return {course: number + 1 for course, number in sessions.items()}


def same_day_students(path, slots):
    """Count students who have more than one exam on the same day."""
    exams = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            exams.setdefault(row["student_id"].strip(), set()).add(row["course"].strip())
    return sum(len({(slots[c] - 1) // len(TIMES) for c in courses}) < len(courses)
               for courses in exams.values())


def make_rows(slots, sizes, start):
    details = load_details()
    days = exam_dates(start, (max(slots.values()) - 1) // len(TIMES) + 1)
    rows, taken = [], set()
    # Largest classes get rooms first within each slot
    for course in sorted(slots, key=lambda c: (slots[c], -sizes[c], c)):
        slot = slots[course] - 1
        day = days[slot // len(TIMES)]
        venue = next((v for v, seats in VENUES
                      if seats >= sizes[course] and (slot, v) not in taken), "TBA")
        taken.add((slot, venue))
        info = details.get(course, {})
        rows.append({
            "day": day.strftime("%A").upper(), "date": day.isoformat(),
            "time": TIMES[slot % len(TIMES)], "venue": venue, "code": course,
            "name": info.get("course_name", "-"),
            "programme": info.get("programme_code", "-"),
            "size": sizes[course], "lecturer": info.get("lecturer", "-"),
        })
    return rows


def csv_link(rows):
    """Pack the timetable into a downloadable link (nothing saved on the server)."""
    if not rows:
        return ""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Day", "Date", "Time", "Venue", "Course code", "Course name",
                     "Programme code", "Class size", "Lecturer"])
    writer.writerows(r.values() for r in rows)
    data = base64.b64encode(out.getvalue().encode("utf-8-sig")).decode()
    return "data:text/csv;base64," + data


PAGE = """
<!doctype html>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Exam Timetable Generator</title>
<style>
  body { font-family: Roboto, Arial, sans-serif; margin: 0; padding: 20px; color: #1f2937; }
  h1 { color: #155dfc; }
  button { background: #155dfc; color: white; border: 0; border-radius: 6px; padding: 9px 18px; }
  .wrap { overflow-x: auto; }
  table { border-collapse: collapse; width: 100%; font-size: 14px; }
  th { background: #155dfc; color: white; font-size: 12px; text-transform: uppercase; }
  th, td { padding: 16px; text-align: left; border-bottom: 1px solid #eee; }
  .code { color: #155dfc; font-weight: bold; }
  .prog { font-size: 12px; color: #6b7280; }
  .size { background: #f0fdf4; color: #15803d; border: 1px solid #bbf7d0;
          border-radius: 20px; padding: 4px 10px; font-weight: bold; }
  .btn { background: #155dfc; color: white; border-radius: 6px; padding: 9px 18px;
         text-decoration: none; font-size: 13px; display: inline-block; }
  @media print {
    @page { size: A4 landscape; margin: 10mm; }
    body { padding: 0; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
    form, .noprint, h1 + p { display: none; }
    th, td { padding: 6px; font-size: 10px; }
  }
</style>
<h1>Exam Timetable Generator</h1>
<p>Upload a CSV with the columns <b>student_id,course</b>.</p>
<form method="post" enctype="multipart/form-data">
  <input type="file" name="file" accept=".csv" required>
  First exam date: <input type="date" name="start" value="{{ start }}" required>
  <button>Generate</button>
</form>
{% if error %}<p style="color:red">{{ error }}</p>{% endif %}
{% if rows %}
<p>Exam sessions: {{ sessions }} | Clashes: {{ clashes }}</p>
<p>Students with two exams in one day: {{ before }} before spacing, <b>{{ after }} now</b></p>
<p class="noprint">
  <a class="btn" href="{{ link }}" download="exam_timetable.csv">Download CSV (Excel)</a>
  <button type="button" onclick="window.print()">Save as PDF</button>
</p>
<div class="wrap"><table>
  <tr><th>Day</th><th>Date</th><th>Time</th><th>Venue</th><th>Course code</th>
      <th>Course name</th><th>Programme code</th><th>Class size</th><th>Lecturer</th></tr>
  {% for r in rows %}
  <tr><td>{{ r.day }}</td><td>{{ r.date }}</td><td>{{ r.time }}</td><td>{{ r.venue }}</td>
      <td class="code">{{ r.code }}</td><td>{{ r.name }}</td><td class="prog">{{ r.programme }}</td>
      <td><span class="size">{{ r['size'] }}</span></td><td>{{ r.lecturer }}</td></tr>
  {% endfor %}
</table></div>
{% endif %}
"""


@app.route("/", methods=["GET", "POST"])
def home():
    rows, sessions, clashes, error = [], 0, 0, None
    before, after = 0, 0
    start = request.form.get("start", "2026-12-08")
    if request.method == "POST":
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "upload.csv")
            request.files["file"].save(path)
            try:
                graph = build_graph(path)
                if graph:
                    basic = colour_graph(graph)
                    slots = space_out(graph, basic)
                    before = same_day_students(path, basic)
                    after = same_day_students(path, slots)
                    sessions = len(set(slots.values()))
                    clashes = count_clashes(graph, slots)
                    rows = make_rows(slots, class_sizes(path), date.fromisoformat(start))
                else:
                    error = "The file has no student records."
            except (KeyError, AttributeError, ValueError):
                error = "Could not read the file. Check the column names and date."
    return render_template_string(PAGE, rows=rows, sessions=sessions,
                                  clashes=clashes, error=error, start=start,
                                  before=before, after=after, link=csv_link(rows))


if __name__ == "__main__":
    app.run(debug=True)
