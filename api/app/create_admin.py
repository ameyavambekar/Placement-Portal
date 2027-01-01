"""Create an admin account: python -m app.create_admin someone@example.com

Run by a person who can reach the database. The website has no way to do this.
The password is asked for, or read from standard input when that is not a terminal.
"""

import sys
from getpass import getpass

from pydantic import TypeAdapter, ValidationError

from . import accounts
from .config import load_settings
from .db import connect, migrate
from .schemas import Email, NewPassword


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python -m app.create_admin someone@example.com")
        return 2
    if sys.stdin.isatty():
        password = getpass("Password: ")
        if getpass("Same password again: ") != password:
            print("The two passwords are different. Nothing was created.")
            return 1
    else:
        password = sys.stdin.readline().rstrip("\r\n")
    try:
        email = TypeAdapter(Email).validate_python(sys.argv[1])
        TypeAdapter(NewPassword).validate_python(password)
    except ValidationError:
        print("Use a valid email address and a password of 10 to 128 characters.")
        return 1

    conn = connect(load_settings())
    try:
        migrate(conn)
        created = accounts.create_admin(conn, email, password)
    finally:
        conn.close()
    print("Admin created." if created else "That email address already has an account.")
    return 0 if created else 1


if __name__ == "__main__":
    sys.exit(main())
