"""Create the website admin login, or set a new password:  python create_admin.py"""
import getpass

from app import auth, store

store.init()
username = input("Username: ").strip()
password = getpass.getpass("New password (at least 10 characters): ")
if not username or len(password) < 10:
    raise SystemExit("Username is empty or the password is too short. Nothing was saved.")
if getpass.getpass("Type it again: ") != password:
    raise SystemExit("The two passwords are different. Nothing was saved.")
auth.set_password(username, password)
print(f"Saved. Log in at /admin as {username}.")
