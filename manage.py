#!/usr/bin/env python
"""คำสั่งจัดการ Django ของโปรเจครายงาน rp_followup_03"""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
