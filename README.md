# Exam Timetable Generator

## Project Description
A Python-based web application that automates examination scheduling using the DSatur graph-colouring algorithm.

## Data Structures and Algorithms Used

- **Graph:** Represents courses as vertices (nodes).
- **Adjacency List:** Stores connections between courses that share students.
- **Graph Colouring:** Assigns different examination slots to conflicting courses.
- **DSatur Algorithm:** Selects the next course based on its saturation degree and degree of connectivity.
- **Greedy Algorithm:** Assigns the smallest available examination slot to each selected course.

## Technologies Used
- Python
- Flask
- CSV
- HTML and CSS

## Features
- Automatic examination scheduling.
- Student examination clash detection.
- Automatic examination date allocation.
- Venue allocation based on class size.
- Course and lecturer information.
- CSV file upload.

## How to Run

1. Install Python.
2. Install dependencies:

   `pip install -r requirements.txt`

3. Run the application:

   `python app.py`

4. Open your browser and visit:

   `http://127.0.0.1:5000`

## Project Files
- `app.py` – Main Flask application.
- `timetable.py` – Graph construction and DSatur algorithm.
- `students.csv` – Student course registration records.
- `courses.csv` – Course information.
- `requirements.txt` – Project dependencies.
