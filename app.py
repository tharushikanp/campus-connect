import os, sqlite3, secrets, re
from pathlib import Path
from datetime import datetime, timezone, timedelta
from flask import Flask, session, request, g, abort, render_template, redirect, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
base = Path(os.getenv("CAMPUS_DATA", app.instance_path))
base.mkdir(exist_ok=True, parents=True)
key = base / "secret"
if not key.exists():
    key.write_text(secrets.token_hex(32))
app.config.update(
    SECRET_KEY=key.read_text(), SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=65536
)
kinds = {"events": "Events", "groups": "Study groups", "news": "Announcements"}


def now():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def connect():
    d = sqlite3.connect(base / "campus.db", timeout=10)
    d.row_factory = sqlite3.Row
    d.execute("pragma foreign_keys=on")
    return d


def init():
    with connect() as d:
        d.executescript(Path(__file__).with_name("schema.sql").read_text())
        if d.execute("select count(*) from users").fetchone()[0]:
            return
        for name, email, pw, admin in [
            ("Campus Office", "admin@campus.test", "OfficeDemo!26", 1),
            ("Enosh Kavishka", "student@campus.test", "CampusDemo!26", 0),
        ]:
            d.execute(
                "insert into users values(null,?,?,?,?)",
                (name, email, generate_password_hash(pw), admin),
            )
        for i, (kind, title, place, body, cap) in enumerate(
            [
                (
                    "events",
                    "CodeFest 2026",
                    "Technology Auditorium",
                    "Bring your laptop for a team coding challenge. Teams of three will form at the venue.",
                    80,
                ),
                (
                    "events",
                    "Golden hour photo walk",
                    "Main Gate",
                    "Explore campus through your lens. Phone cameras welcome.",
                    24,
                ),
                (
                    "events",
                    "Designing for everyone",
                    "Studio 02",
                    "Try accessibility checks on your first mobile prototype.",
                    32,
                ),
                (
                    "groups",
                    "Network engineering",
                    "Lab 01",
                    "Tuesdays at 4 PM. Bring your subnetting questions and lab notes.",
                    12,
                ),
                (
                    "groups",
                    "Database study circle",
                    "Library • Room B",
                    "Thursday at 2 PM. Practice SQL joins and ER modelling.",
                    8,
                ),
                (
                    "news",
                    "Extended library hours",
                    "Library",
                    "The reading room will stay open until 8 PM on weekdays during revision week.",
                    0,
                ),
                (
                    "news",
                    "Student society applications",
                    "Student Affairs",
                    "Collect a membership form at the student affairs counter before Friday.",
                    0,
                ),
            ]
        ):
            date = (
                (now() + timedelta(days=i * 3 + 2))
                .replace(hour=14 + i, minute=0)
                .strftime("%Y-%m-%dT%H:%M")
                if kind == "events"
                else ""
            )
            d.execute(
                "insert into items values(null,?,?,?,?,?,?,1)",
                (kind, title, place, body, cap, date),
            )
            if kind == "groups":
                d.execute("insert into members values(?,1)", (i + 1,))
        d.executescript("insert into members values(1,2),(4,2);")


init()


def sql(q, *args):
    return g.db.execute(q, args)


@app.before_request
def setup():
    g.db = connect()
    g.user = sql("select * from users where id=?", session.get("uid")).fetchone()
    if "token" not in session:
        session["token"] = secrets.token_hex(24)
    if request.method == "POST" and request.form.get("csrf") != session["token"]:
        abort(400)
    if not g.user and request.endpoint not in ("auth", "static"):
        return redirect("/login")


@app.teardown_request
def close(error):
    if "db" in g:
        g.db.close()


def done(url, msg):
    g.db.commit()
    flash(msg)
    return redirect(url)


def field(k, n):
    v = request.form.get(k, "").strip()
    if not 0 < len(v) <= n:
        abort(400)
    return v


@app.route("/login", methods=["GET", "POST"])
@app.route("/signup", methods=["GET", "POST"])
def auth():
    signup = request.path == "/signup"
    if request.method == "POST":
        email = field("email", 180).lower()
        pw = request.form.get("password", "")
        u = sql("select * from users where email=?", email).fetchone()
        if signup:
            if (
                u
                or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email)
                or not 8 <= len(pw) <= 128
            ):
                flash("Use an unused email and a password of 8–128 characters.")
            else:
                sql(
                    "insert into users values(null,?,?,?,0)",
                    field("name", 50),
                    email,
                    generate_password_hash(pw),
                )
                return done("/login", "Account created. Sign in to continue.")
        elif u and check_password_hash(u["password"], pw):
            session.clear()
            session["uid"] = u["id"]
            return redirect("/")
        else:
            flash("Check your email and password.")
    return render_template("auth.html", signup=signup)


@app.post("/logout")
def logout():
    session.clear()
    return redirect("/login")


def item(i):
    r = sql("select * from items where id=?", i).fetchone()
    if not r:
        abort(404)
    return r


def manages(r):
    return g.user["admin"] or r["owner"] == g.user["id"]


def joined(i):
    return sql(
        "select 1 from members where item=? and person=?", i, g.user["id"]
    ).fetchone()


@app.context_processor
def context():
    return dict(
        kinds=kinds,
        manages=manages,
        stamp=now().strftime("%Y-%m-%dT%H:%M"),
        date=datetime.fromisoformat,
        today=now().strftime("%A, %d %B"),
    )


@app.get("/")
@app.get("/<page>")
@app.get("/item/<int:i>")
def show(page="home", i=None):
    if page not in [*kinds, "home", "mine"]:
        abort(404)
    q = request.args.get("q", "").strip()
    rows = sql(
        """select a.*,u.name, (select count(*) from members where item=a.id) as total,
 exists(select 1 from members where item=a.id and person=?) as mine
 from items a join users u on a.owner=u.id
 where instr(lower(title||' '||place||' '||body),lower(?))>0
 order by case when starts> ? then 0 when starts='' then 1 else 2 end, starts,id desc""",
        g.user["id"],
        "" if i else q,
        now().isoformat(),
    ).fetchall()
    r = None
    people = posts = []
    if i:
        r = next((x for x in rows if x["id"] == i), None)
        if not r:
            abort(404)
        page = r["kind"]
        if manages(r):
            people = sql(
                "select name,email from members join users on person=users.id where item=?",
                i,
            ).fetchall()
        if r["kind"] == "groups" and (r["mine"] or manages(r)):
            posts = sql(
                "select name,message,created from posts join users on person=users.id where item=? order by posts.id desc",
                i,
            ).fetchall()
    if page == "mine":
        rows = [
            x for x in rows if x["mine"] or manages(x) and x["owner"] == g.user["id"]
        ]
    return render_template(
        "index.html", **dict(page=page, q=q, rows=rows, r=r, people=people, posts=posts)
    )


@app.route("/new/<kind>", methods=["GET", "POST"])
@app.route("/edit/<int:i>", methods=["GET", "POST"])
def edit(kind=None, i=None):
    r = item(i) if i else None
    if r:
        kind = r["kind"]
    if (
        kind not in kinds
        or (r and not manages(r))
        or (kind != "groups" and not g.user["admin"])
    ):
        abort(403)
    if request.method == "POST":
        g.db.execute("begin immediate")
        cap = 0 if kind == "news" else request.form.get("cap", type=int)
        starts = field("starts", 16) if kind == "events" else ""
        try:
            if starts and datetime.strptime(starts, "%Y-%m-%dT%H:%M") <= now():
                raise ValueError
            if kind != "news" and (
                not cap
                or not 1 <= cap <= 10000
                or cap
                < sql("select count(*) from members where item=?", i).fetchone()[0]
            ):
                raise ValueError
        except ValueError:
            flash(
                "Check future date and capacity. Keep enough seats for existing members."
            )
        else:
            args = (
                field("title", 80),
                field("place", 80),
                field("body", 2000),
                cap,
                starts,
            )
            if r:
                sql(
                    "update items set title=?,place=?,body=?,cap=?,starts=? where id=?",
                    *args,
                    i,
                )
            else:
                i = sql(
                    "insert into items values(null,?,?,?,?,?,?,?)",
                    kind,
                    *args,
                    g.user["id"],
                ).lastrowid
                if kind == "groups":
                    sql("insert into members values(?,?)", i, g.user["id"])
            return done("/item/" + str(i), "Saved successfully.")
    return render_template("edit.html", r=r, kind=kind, page=kind)


@app.post("/item/<int:i>/<action>")
def change(i, action):
    sql("begin immediate")
    r = item(i)
    uid = g.user["id"]
    group = r["kind"] == "groups"
    if action == "delete" and manages(r):
        sql("delete from items where id=?", i)
        return done("/" + r["kind"], "Removed.")
    if action == "post" and group and (joined(i) or manages(r)):
        sql(
            "insert into posts values(null,?,?,?,?)",
            i,
            uid,
            field("message", 1000),
            now().strftime("%d %b %H:%M"),
        )
    elif action in ("join", "leave") and r["kind"] != "news":
        if r["starts"] and r["starts"] <= now().isoformat():
            abort(409)
        if action == "leave":
            if group and uid == r["owner"]:
                abort(403)
            sql("delete from members where item=? and person=?", i, uid)
        elif (
            sql("select count(*) from members where item=?", i).fetchone()[0]
            >= r["cap"]
        ):
            return done(f"/item/{i}", "All places are taken.")
        else:
            sql("insert or ignore into members values(?,?)", i, uid)
    else:
        abort(403)
    return done(
        f"/item/{i}",
        (
            "Message sent."
            if action == "post"
            else "Registration updated." if not group else "Membership updated."
        ),
    )


if __name__ == "__main__":
    app.run()
