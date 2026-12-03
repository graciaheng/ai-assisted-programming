#!/usr/bin/env python3
"""Exam Season To-Do command-line application."""

import argparse
import datetime as dt
import json
import sys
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
    """A collection of tasks with persistent IDs and priority ordering."""

    _priority_order = {"high": 0, "medium": 1, "low": 2}

    def __init__(self):
        self.tasks = {}
        self._next_id = 1
        self._free_ids = set()

    def add(self, title, priority="medium", due=None):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be blank.")
        if not isinstance(priority, str) or priority not in self._priority_order:
            raise ValueError("Priority must be low, medium or high.")
        if due is not None and (
            not isinstance(due, dt.date) or isinstance(due, dt.datetime)
        ):
            raise ValueError("Due date must be a datetime.date or None.")

        if self._free_ids:
            task_id = min(self._free_ids)
            self._free_ids.remove(task_id)
        else:
            task_id = self._next_id
            self._next_id += 1

        task = Task(task_id, title.strip(), priority, due)
        self.tasks[task_id] = task
        return task_id

    def complete(self, task_id):
        if task_id not in self.tasks:
            raise KeyError(task_id)
        task = self.tasks[task_id]
        if task.done:
            raise ValueError(f"Task {task_id} is already done.")
        task.done = True

    def pending(self):
        pending = [task for task in self.tasks.values() if not task.done]
        return sorted(
            pending,
            key=lambda task: (
                self._priority_order[task.priority],
                task.due is None,
                task.due or dt.date.max,
                task.id,
            ),
        )

    def overdue(self, today=None):
        if today is None:
            today = dt.date.today()
        if not isinstance(today, dt.date):
            raise ValueError("Today must be a datetime.date.")
        return [
            task
            for task in self.pending()
            if task.due is not None and task.due < today
        ]

    def delete(self, task_id):
        if task_id not in self.tasks:
            raise KeyError(task_id)
        task = self.tasks.pop(task_id)
        self._free_ids.add(task_id)
        return task

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "next_id": self._next_id,
            "free_ids": sorted(self._free_ids),
            "tasks": [
                {
                    "id": task.id,
                    "title": task.title,
                    "priority": task.priority,
                    "due": task.due.isoformat() if task.due is not None else None,
                    "done": task.done,
                }
                for task in sorted(self.tasks.values(), key=lambda item: item.id)
            ],
        }
        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
            file.write("\n")

    @classmethod
    def load(cls, path):
        path = Path(path)
        todo = cls()
        if not path.exists():
            todo.save(path)
            return todo

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as error:
            raise ValueError(f"Cannot read tasks: invalid JSON ({error}).")

        if isinstance(data, list):
            raw_tasks = data
            saved_next_id = None
            saved_free_ids = []
        elif isinstance(data, dict):
            raw_tasks = data.get("tasks", [])
            saved_next_id = data.get("next_id")
            saved_free_ids = data.get("free_ids", [])
        else:
            raise ValueError("Cannot read tasks: invalid task file.")

        for raw in raw_tasks:
            try:
                task_id = int(raw["id"])
                title = raw["title"]
                priority = raw["priority"]
                due_raw = raw.get("due")
                done = bool(raw.get("done", False))
            except (KeyError, TypeError, ValueError) as error:
                raise ValueError("Cannot read tasks: invalid task data.") from error

            if not isinstance(title, str) or not title.strip():
                raise ValueError("Cannot read tasks: task title is blank.")
            if priority not in cls._priority_order:
                raise ValueError("Cannot read tasks: invalid task priority.")

            due = None
            if due_raw is not None:
                if not isinstance(due_raw, str):
                    raise ValueError("Cannot read tasks: invalid due date.")
                try:
                    due = dt.date.fromisoformat(due_raw)
                except ValueError as error:
                    raise ValueError(
                        "Cannot read tasks: invalid due date; use YYYY-MM-DD."
                    ) from error

            todo.tasks[task_id] = Task(task_id, title, priority, due, done)

        if saved_next_id is not None:
            try:
                todo._next_id = int(saved_next_id)
            except (TypeError, ValueError) as error:
                raise ValueError("Cannot read tasks: invalid next id.") from error
        else:
            todo._next_id = max(todo.tasks, default=0) + 1

        todo._free_ids = {
            int(task_id)
            for task_id in saved_free_ids
            if int(task_id) not in todo.tasks
        }
        return todo


def parse_due(value):
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError("Due date must be in YYYY-MM-DD format.")


def print_task(task):
    due = task.due.isoformat() if task.due is not None else "no due date"
    status = "done" if task.done else "pending"
    print(f"[{status}] #{task.id}  {task.priority}  {due}  {task.title}")


def main(argv=None):
    tasks_path = Path("tasks.json")
    parser = argparse.ArgumentParser(description="Keep track of exam-season tasks.")
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="Add a task")
    add_parser.add_argument("title")
    add_parser.add_argument("--priority", choices=["low", "medium", "high"], default="medium")
    add_parser.add_argument("--due", type=parse_due)

    commands.add_parser("list", help="List pending tasks")

    done_parser = commands.add_parser("done", help="Mark a task done")
    done_parser.add_argument("id", type=int)

    delete_parser = commands.add_parser("delete", help="Delete a task")
    delete_parser.add_argument("id", type=int)

    commands.add_parser("overdue", help="List overdue tasks")

    args = parser.parse_args(argv)

    try:
        todos = TodoList.load(tasks_path)

        if args.command == "add":
            task_id = todos.add(args.title, args.priority, args.due)
            todos.save(tasks_path)
            print(f"Added task {task_id}: {args.title}")
        elif args.command == "list":
            tasks = todos.pending()
            if not tasks:
                print("No pending tasks.")
            for task in tasks:
                print_task(task)
        elif args.command == "done":
            todos.complete(args.id)
            todos.save(tasks_path)
            print(f"Completed task {args.id}.")
        elif args.command == "delete":
            task = todos.delete(args.id)
            todos.save(tasks_path)
            print(f"Deleted task {task.id}: {task.title}")
        elif args.command == "overdue":
            tasks = todos.overdue()
            if not tasks:
                print("No overdue tasks.")
            for task in tasks:
                print_task(task)
    except (ValueError, KeyError) as error:
        message = error.args[0] if isinstance(error, KeyError) else str(error)
        if isinstance(error, KeyError):
            message = f"No task with ID {message}."
        print(message, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
