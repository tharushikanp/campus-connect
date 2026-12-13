# Campus Connect

**Discover campus events, find study partners and keep up with university announcements.**

Campus Connect is an independent academic project inspired by the University of Vavuniya. It gives students one place to see what is happening, reserve a seat and return to the groups they have joined. The sample events and notices are fictional.

[Quick start](#quick-start) · [Demo accounts](#demo-accounts) · [Architecture](#architecture) · [Registration workflow](#registration-workflow) · [Database design](#database-design) · [Testing](#testing)

![Campus Connect desktop dashboard in light mode showing upcoming events and seat availability](docs/desktop.png)

<details>
<summary>View the mobile dashboard in dark mode</summary>

<img src="docs/mobile.png" width="320" alt="Mobile view with navigation, search and an event card in dark mode">

</details>

## What students can do

Imagine a student looking for a networking workshop. They search for the topic, check the venue and remaining seats, then register. The event appears in **My space** alongside their study groups. If their plans change, they can cancel before the event starts and release the seat for someone else.

| Student need | How Campus Connect handles it |
| --- | --- |
| Find activities between lectures | Search titles, locations and descriptions from the overview or within a section. |
| Know whether a place is available | Event cards show remaining seats. The server checks capacity again when a student registers. |
| Organize a revision session | Create a study group with a location, meeting details and a membership limit. The creator takes the first place. |
| Keep discussion within the group | Members and administrators can read and post messages. Refresh the page to see new replies. |
| Catch up on campus notices | Read announcements with a publisher and full description. |
| Return to personal commitments | **My space** collects joined and owned items. The browser remembers the selected theme. |

## Quick start

Install **Python 3.11 or later** and open a terminal in the folder containing `app.py`. The first dependency installation requires internet access. SQLite is included with Python.

### Windows

Double-click **start.bat** or run these commands in Command Prompt.

```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)**. Press **Ctrl+C** in the terminal to stop the server.

On first launch, the app creates a SQLite database and session signing key in `instance/`. To start a separate demo without changing existing records, set the `CAMPUS_DATA` environment variable to a new empty directory before launching.

## Demo accounts

Choose **Try a demo account** on the sign-in screen or use the credentials below. New sign-ups receive student access.

| Role | Email | Password |
| --- | --- | --- |
| Student | `student@campus.test` | `CampusDemo!26` |
| Administrator | `admin@campus.test` | `OfficeDemo!26` |

> [!WARNING]
> These credentials are public and intended for local demonstrations. Use fictional data. Group owners and administrators can see participant email addresses.

## Roles and permissions

Group ownership applies to the specific group a user creates. It does not grant administrator access.

| Action | Student | Administrator |
| --- | --- | --- |
| Browse, search and register for events | Yes | Yes |
| Publish, edit or delete events and announcements | No | Yes |
| Create study groups | Yes | Yes |
| Edit or delete a group | Own groups | All groups |
| View participant names and emails | Own groups | All groups and events |
| Read and post in a group | Joined groups | All groups |

A group owner cannot leave their own group. Messages remain after a member leaves. Deleting a group permanently removes its memberships and discussion.

## Architecture

Flask handles authentication, permissions and form submissions. Jinja renders HTML on the server. JavaScript handles browser preferences and demo sign-in helpers. SQLite stores shared records.

```mermaid
flowchart TD
    B["Browser"] -->|"GET pages and POST forms"| F["Flask routes"]
    B <-->|"Theme preference"| L["Browser local storage"]
    F --> A{"Session and permission checks"}
    A -->|"Allowed"| S["Application logic"]
    A -->|"Denied"| R["Sign-in redirect or error"]
    S <-->|"SQL transactions"| D[("SQLite")]
    S --> J["Jinja templates"]
    J -->|"Rendered HTML"| B
```

## Registration workflow

Event times use **Sri Lanka local time (UTC+05:30)**. Registration and cancellation close when the event starts.

```mermaid
flowchart TD
    A["Open event"] --> B{"Has it started?"}
    B -->|Yes| C["Registration closed"]
    B -->|No| D{"Already registered?"}
    D -->|Yes| E["Offer cancellation"]
    E -->|"Student cancels"| F["Release seat"]
    D -->|No| G{"Seat available?"}
    G -->|No| H["Show full status"]
    G -->|Yes| I["Student selects Register now"]
    I --> J{"Server rechecks time and capacity"}
    J -->|Available| K["Save registration"]
    J -->|Full| H
    J -->|Started| C
    K --> M["Show updated event"]
    F --> M
```

### UML sequence diagram

Two students may see the last seat at the same time. The server starts a SQLite write transaction **before** checking capacity. The second request must wait for the first write to finish and then check the updated count.

```mermaid
sequenceDiagram
    actor Student
    participant App as Flask
    participant DB as SQLite
    Student->>App: Submit registration
    App->>App: Check session and CSRF token
    App->>DB: BEGIN IMMEDIATE and read event
    DB-->>App: Start time and capacity
    alt Event already started
        App-->>Student: 409 Conflict
        App->>DB: Roll back on connection close
    else Event open
        App->>DB: Count registrations
        DB-->>App: Current count
        alt Full
            App->>DB: Commit without adding a row
            App-->>Student: Display capacity warning
        else Space available
            App->>DB: Insert membership or ignore duplicate
            App->>DB: Commit
            App-->>Student: Redirect to event details
        end
    end
```

## Database design

Events, groups and announcements share a title, description and owner. A single `items` table stores these common fields. The `kind` column determines which actions the application permits.

```mermaid
erDiagram
    USERS ||--o{ ITEMS : owns
    USERS ||--o{ MEMBERS : participates
    ITEMS ||--o{ MEMBERS : includes
    USERS ||--o{ POSTS : writes
    ITEMS ||--o{ POSTS : hosts
    USERS {
        int id PK
        text name
        text email UK
        text password
        int admin
    }
    ITEMS {
        int id PK
        text kind
        text title
        text place
        text body
        int cap
        text starts
        int owner FK
    }
    MEMBERS {
        int item PK, FK
        int person PK, FK
    }
    POSTS {
        int id PK
        int item FK
        int person FK
        text message
        text created
    }
```

- **Users** have unique email addresses. The password field contains a salted hash.
- **Items** use `events`, `groups` or `news` as their type. For announcements, the location field holds the publisher.
- **Members** connects users to events and groups. Its composite primary key prevents duplicate entries. Remaining places equal capacity minus the number of membership rows.
- **Posts** belong to a group and reference their author. Deleting the parent item removes related posts and memberships through cascading foreign keys.

See the [SQL schema](schema.sql) and [UML class diagram](docs/Design.md#uml-class-diagram) for implementation and domain details.

## Testing

Run the integration suite from the project root. It uses a temporary database separate from your demo data.

**Windows**

```bat
.venv\Scripts\python -m unittest -v
```

**macOS and Linux** with the virtual environment active

```bash
python -m unittest -v
```

The five tests cover sign-up and login, permission checks and CSRF protection, group discussion access, event capacity and cancellations, and announcement management. [GitHub Actions](.github/workflows/tests.yml) runs the suite on pushes and pull requests.

### Five-minute demonstration

1. Sign in as administrator and publish a future event with one seat.
2. Open a private browser window, sign in as a student and register. Verify that the event appears in **My space**.
3. Refresh the administrator window. Check the participant list and full status.
4. Cancel as the student. Refresh the administrator view and verify that one seat is available again.
5. Create a study group, join from the second account and exchange messages. Switch themes and reload to check that the preference persists.

## Repository guide

| Path | Purpose |
| --- | --- |
| [docs/SRS.md](docs/SRS.md) | Student needs, requirements, assumptions and acceptance criteria |
| [docs/Design.md](docs/Design.md) | UML diagrams, registration workflow and relational model |
| [app.py](app.py) | Flask routes, session handling, permissions and database operations |
| [templates/](templates/) | Jinja templates for authentication, browsing and editing |
| [static/](static/) | Responsive styles and custom campus illustration |
| [test_app.py](test_app.py) | Integration tests |
| [start.bat](start.bat) | Windows setup and launch script |

## Publishing on GitHub

Create an empty repository named `campus-connect`. Replace `YOUR_USERNAME` with your GitHub username and run the following commands from the extracted project root.

```bash
git init
git add .
git status
```

Confirm that `instance/`, `.venv/` and any private data are absent from the staged files. Keep the `docs/` directory so the screenshots and design links work.

```bash
git commit -m "Build Campus Connect university community portal"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/campus-connect.git
git push -u origin main
```

## Deployment considerations

GitHub hosts the source and renders this README. The application needs a Python server with persistent storage. GitHub Pages cannot run Flask.

Before public deployment, remove the demo account seeding and credential autofill buttons, replace demo credentials and signing keys, verify university identities, and configure HTTPS, secure cookies, login throttling, backups and a production WSGI server. Review roster visibility and message retention with the university before collecting real student data.
