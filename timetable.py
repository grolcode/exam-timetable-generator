import csv
from itertools import combinations


def build_graph(path):
    """Courses are nodes. An edge means two courses share a student."""
    students = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            students.setdefault(row["student_id"].strip(), set()).add(row["course"].strip())

    graph = {}
    for courses in students.values():
        for c in courses:
            graph.setdefault(c, set())
        for a, b in combinations(courses, 2):
            graph[a].add(b)
            graph[b].add(a)
    return graph


def colour_graph(graph):
    """DSatur: always colour the most constrained course next."""
    slots = {}
    while len(slots) < len(graph):
        def priority(c):
            used = {slots[n] for n in graph[c] if n in slots}
            return (len(used), len(graph[c]))

        course = max(sorted(c for c in graph if c not in slots), key=priority)
        used = {slots[n] for n in graph[course] if n in slots}
        slot = 1
        while slot in used:
            slot += 1
        slots[course] = slot
    return slots


def count_clashes(graph, slots):
    return sum(slots[a] == slots[b] for a in graph for b in graph[a]) // 2


if __name__ == "__main__":
    graph = build_graph("students.csv")
    slots = colour_graph(graph)
    for course, slot in sorted(slots.items(), key=lambda x: (x[1], x[0])):
        print(f"Slot {slot}: {course}")
    print("Clashes:", count_clashes(graph, slots))
