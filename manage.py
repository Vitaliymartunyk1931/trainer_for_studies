#!/usr/bin/env python
"""Утиліта командного рядка Django."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Не вдалося імпортувати Django. Переконайтеся, що він встановлений "
            "і доступний у PYTHONPATH, а віртуальне середовище активоване."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
