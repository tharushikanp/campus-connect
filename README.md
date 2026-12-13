# Campus Connect

A university community portal for finding campus events, forming study groups and reading announcements. Independent academic demo themed around the University of Vavuniya. All sample activities are fictional.

**Python 3.11+ · Flask · SQLite · Jinja · CSS · JavaScript**

## Windows quick start

Extract the archive. Install Python with the Windows launcher, then double-click **start.bat** or open CMD in the directory containing app.py and run

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

On macOS/Linux use `python3 -m venv .venv`, then `source .venv/bin/activate`, `python -m pip install -r requirements.txt` and `python app.py`.

Visit http://127.0.0.1:5000 and stop with Ctrl+C. Initial dependency installation requires internet. The database and signing key are generated locally in instance/. Keep this directory private. Set CAMPUS_DATA to a different empty directory to start a separate demo.

| Role | Email | Password |
|---|---|---|
| Student | student@campus.test | CampusDemo!26 |
| Admin | admin@campus.test | OfficeDemo!26 |

## Demo walkthrough

1. Sign in as admin. Open Events → Create and publish a future event with one seat. Use Sri Lanka local time.
2. In a private window sign in as a student. Search the title, register and open My space. Refresh the admin view and inspect the participant list.
3. Cancel the booking. Refresh to see the seat reopen.
4. Create a study group. Invite a second student to find it by name, join and post a question. Open the group again to read replies.
5. Publish an announcement as admin. Switch themes and refresh to verify the browser remembers your preference.

## Project map

- [Student needs and SRS](docs/SRS.md)
- [UML, registration workflow and ER model](docs/Design.md)
- [SQLite schema](schema.sql) and [Flask routes](app.py)
- [Integration tests](test_app.py) run with `python -m unittest -v` in the activated environment. GitHub Actions runs the suite on pushes and pull requests.

## Publish the source

Create an empty GitHub repository called campus-connect. From the extracted project root run these commands after replacing YOUR_USERNAME.

```sh
git init
git add .
git status
git commit -m "Build Campus Connect community portal"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/campus-connect.git
git push -u origin main
```

Check that instance/ and .venv/ are absent from git status. GitHub Pages cannot run Flask.

## Local demo boundary

The built-in accounts and autofill buttons are public. Before any public hosting remove sample seeding and demo buttons, provision fresh accounts and keys, verify institutional identity, add login throttling, HTTPS, secure cookies, backups and a production WSGI server. Group owners and admins can view participant email addresses. Use fictional data. Group messages persist after a member leaves. Deleting an item removes its registrations and discussion permanently.
