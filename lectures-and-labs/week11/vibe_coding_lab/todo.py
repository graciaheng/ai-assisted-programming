"""Exam Season To-Do command-line application."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class Task:
    id: int
    title: str
    priority: str
    due: Optional[dt.date]
    done: bool = False


class TodoList:
    """An in-memory collection of tasks."""

    PRIORITIES = ("low", "medium", "high")

    def __init__(self):
        self.tasks = {}
        self._next_id = 1

    def add(self, title, priority="medium", due=None):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title must not be blank")
        if priority not in self.PRIORITIES:
            raise ValueError("priority must be low, medium or high")
        if due is not None and not isinstance(due, dt.date):
            raise ValueError("due must be a datetime.date or None")

        task = Task(
            id=self._next_id,
            title=title.strip(),
            priority=priority,
            due=due,
        )
        self.tasks[task.id] = task
        self._next_id += 1
        return task.id

    def complete(self, task_id):
        if task_id not in self.tasks:
            raise KeyError(f"unknown task id: {task_id}")
        self.tasks[task_id].done = True

    def pending(self):
        priority_rank = {"high": 0, "medium": 1, "low": 2}

        def sort_key(task):
            due_key = (task.due is None, task.due or dt.date.max)
            return priority_rank[task.priority], due_key

        return sorted(
            (task for task in self.tasks.values() if not task.done),
            key=sort_key,
        )

    def overdue(self, today=None):
        if today is None:
            today = dt.date.today()
        if not isinstance(today, dt.date):
            raise ValueError("today must be a datetime.date")
        return [
            task
            for task in self.pending()
            if task.due is not None and task.due < today
        ]

    def save(self, path):
        path = Path(path)
        data = {
            "next_id": self._next_id,
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "priority": task.priority,
                    "due": task.due.isoformat() if task.due is not None else None,
                    "done": task.done,
                }
                for task in self.tasks.values()
            ],
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path):
        path = Path(path)
        todo = cls()
        if not path.exists():
            return todo

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid task file: {path}") from exc

        if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
            raise ValueError(f"invalid task file: {path}")

        for item in data["tasks"]:
            if not isinstance(item, dict):
                raise ValueError(f"invalid task file: {path}")
            try:
                task_id = int(item["id"])
                title = item["title"]
                priority = item["priority"]
                due_text = item["due"]
                done = item["done"]
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"invalid task file: {path}") from exc

            due = None
            if due_text is not None:
                if not isinstance(due_text, str):
                    raise ValueError(f"invalid task file: {path}")
                try:
                    due = dt.date.fromisoformat(due_text)
                except ValueError as exc:
                    raise ValueError(f"invalid task file: {path}") from exc

            if not isinstance(done, bool):
                raise ValueError(f"invalid task file: {path}")
            if priority not in cls.PRIORITIES:
                raise ValueError(f"invalid task file: {path}")
            if not isinstance(title, str) or not title.strip():
                raise ValueError(f"invalid task file: {path}")

            todo.tasks[task_id] = Task(
                id=task_id,
                title=title.strip(),
                priority=priority,
                due=due,
                done=done,
            )

        stored_next_id = data.get("next_id")
        if isinstance(stored_next_id, int) and stored_next_id >= 1:
            todo._next_id = stored_next_id
        elif todo.tasks:
            todo._next_id = max(todo.tasks) + 1
        else:
            todo._next_id = 1

        if todo.tasks:
            todo._next_id = max(todo._next_id, max(todo.tasks) + 1)
        return todo


def _print_tasks(tasks):
    for task in tasks:
        due_text = task.due.isoformat() if task.due is not None else "-"
        status = "done" if task.done else "pending"
        print(f"{task.id}: [{task.priority}] {task.title} due={due_text} ({status})")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exam Season To-Do")
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="add a task")
    add_parser.add_argument("title")
    add_parser.add_argument("--priority", default="medium", choices=TodoList.PRIORITIES)
    add_parser.add_argument("--due")

    done_parser = subparsers.add_parser("done", help="mark a task done")
    done_parser.add_argument("task_id", type=int)

    subparsers.add_parser("list", help="list pending tasks")
    subparsers.add_parser("overdue", help="list overdue tasks")

    args = parser.parse_args(argv)
    task_file = Path(__file__).with_name("tasks.json")

    todo = TodoList.load(task_file)
    try:
        if args.command == "add":
            due = dt.date.fromisoformat(args.due) if args.due else None
            task_id = todo.add(args.title, args.priority, due)
            todo.save(task_file)
            print(f"Added task {task_id}")
        elif args.command == "done":
            todo.complete(args.task_id)
            todo.save(task_file)
            print(f"Completed task {args.task_id}")
        elif args.command == "list":
            _print_tasks(todo.pending())
        elif args.command == "overdue":
            _print_tasks(todo.overdue())
    except (ValueError, KeyError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
