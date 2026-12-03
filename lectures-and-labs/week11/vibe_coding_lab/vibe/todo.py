#!/usr/bin/env python3
"""A small command-line to-do app for exam season. Tasks are saved in ~/.exam_todo.json."""

import argparse
import json
from datetime import date
from pathlib import Path

TASKS_FILE = Path.home() / ".exam_todo.json"
PRIORITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def load_tasks():
    try:
        with TASKS_FILE.open(encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as error:
        raise SystemExit(f"Cannot read {TASKS_FILE}: invalid JSON ({error}).")


def save_tasks(tasks):
    temporary_file = TASKS_FILE.with_suffix(".tmp")
    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(tasks, file, indent=2)
        file.write("\n")
    temporary_file.replace(TASKS_FILE)


def parse_date(value):
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise argparse.ArgumentTypeError("Use a date in YYYY-MM-DD format.")


def find_task(tasks, task_id):
    for task in tasks:
        if task["id"] == task_id:
            return task
    raise SystemExit(f"No task with ID {task_id}.")


def add_task(args):
    tasks = load_tasks()
    task_id = max((task["id"] for task in tasks), default=0) + 1
    tasks.append({
        "id": task_id,
        "title": args.title,
        "priority": args.priority,
        "due": args.due,
        "done": False,
    })
    save_tasks(tasks)
    print(f"Added task {task_id}: {args.title}")


def list_tasks(_args):
    tasks = load_tasks()
    if not tasks:
        print("No tasks yet. Add one with: todo.py add \"Review biology notes\"")
        return

    today = date.today().isoformat()
    tasks.sort(key=lambda task: (
        task["done"],
        task["due"] or "9999-12-31",
        PRIORITY_ORDER[task["priority"]],
    ))

    for task in tasks:
        status = "✓" if task["done"] else " "
        due = task["due"] or "no due date"
        if not task["done"] and task["due"] and task["due"] < today:
            due += " (overdue)"
        print(
            f"[{status}] #{task['id']}  "
            f"{task['priority'].upper():6}  {due:22}  {task['title']}"
        )


def complete_task(args):
    tasks = load_tasks()
    task = find_task(tasks, args.id)
    task["done"] = True
    save_tasks(tasks)
    print(f"Completed task {args.id}: {task['title']}")


def remove_task(args):
    tasks = load_tasks()
    task = find_task(tasks, args.id)
    tasks.remove(task)
    save_tasks(tasks)
    print(f"Removed task {args.id}: {task['title']}")


def main():
    parser = argparse.ArgumentParser(description="Keep your exam-season tasks organized.")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add", help="Add a task")
    add.add_argument("title", help="What you need to do")
    add.add_argument("--priority", choices=PRIORITY_ORDER, default="medium")
    add.add_argument("--due", type=parse_date, help="Due date (YYYY-MM-DD)")
    add.set_defaults(func=add_task)

    show = commands.add_parser("list", help="List tasks")
    show.set_defaults(func=list_tasks)

    done = commands.add_parser("done", help="Mark a task as complete")
    done.add_argument("id", type=int, help="Task ID")
    done.set_defaults(func=complete_task)

    remove = commands.add_parser("remove", help="Delete a task")
    remove.add_argument("id", type=int, help="Task ID")
    remove.set_defaults(func=remove_task)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()