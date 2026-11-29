from datetime import date, datetime
import os
import sqlite3
import secrets
import string
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

from data_structures import RailwayGraph, Queue, Stack

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.environ.get("RAILWAY_DB", os.path.join(BASE_DIR, "railway.db"))

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "indian-railways-secret-key-demo-2026")

# Comprehensive station network graph with bidirectional routes
STATION_GRAPH_DATA = {
    "Chennai": ["Katpadi", "Villupuram", "Delhi", "Bengaluru"],
    "Katpadi": ["Chennai", "Bengaluru", "Salem"],
    "Bengaluru": ["Katpadi", "Mysuru", "Salem", "Chennai"],
    "Mysuru": ["Bengaluru"],
    "Villupuram": ["Chennai", "Trichy"],
    "Trichy": ["Villupuram", "Madurai", "Erode"],
    "Madurai": ["Trichy"],
    "Salem": ["Katpadi", "Bengaluru", "Erode"],
    "Erode": ["Salem", "Coimbatore", "Trichy"],
    "Coimbatore": ["Erode"],
    "Delhi": ["Chennai", "Mumbai"],
    "Mumbai": ["Delhi"],
}
GRAPH = RailwayGraph(STATION_GRAPH_DATA)
ACTION_HISTORY = Stack(limit=20)

# Station directory with official codes
STATIONS = [
    {"city": "Chennai", "name": "Chennai Central", "code": "MAS"},
    {"city": "Bengaluru", "name": "KSR Bengaluru", "code": "SBC"},
    {"city": "Mysuru", "name": "Mysuru Junction", "code": "MYS"},
    {"city": "Katpadi", "name": "Katpadi Junction", "code": "KPD"},
    {"city": "Coimbatore", "name": "Coimbatore Junction", "code": "CBE"},
    {"city": "Madurai", "name": "Madurai Junction", "code": "MDU"},
    {"city": "Trichy", "name": "Tiruchchirappalli Junction", "code": "TPJ"},
    {"city": "Salem", "name": "Salem Junction", "code": "SA"},
    {"city": "Erode", "name": "Erode Junction", "code": "ED"},
    {"city": "Villupuram", "name": "Villupuram Junction", "code": "VM"},
    {"city": "Delhi", "name": "New Delhi", "code": "NDLS"},
    {"city": "Mumbai", "name": "Mumbai Central", "code": "BCT"},
]

POPULAR_ROUTES = [
    {
        "source": "Chennai", "source_code": "MAS",
        "destination": "Bengaluru", "destination_code": "SBC",
        "distance": "360 km", "duration": "4h 30m",
        "train_count": 8, "starting_fare": 380,
        "tag": "High Demand"
    },
    {
        "source": "Chennai", "source_code": "MAS",
        "destination": "Coimbatore", "destination_code": "CBE",
        "distance": "495 km", "duration": "7h 55m",
        "train_count": 6, "starting_fare": 450,
        "tag": "Scenic Route"
    },
    {
        "source": "Chennai", "source_code": "MAS",
        "destination": "Madurai", "destination_code": "MDU",
        "distance": "497 km", "duration": "7h 15m",
        "train_count": 5, "starting_fare": 490,
        "tag": "Express"
    },
    {
        "source": "Bengaluru", "source_code": "SBC",
        "destination": "Mysuru", "destination_code": "MYS",
        "distance": "139 km", "duration": "2h 15m",
        "train_count": 12, "starting_fare": 190,
        "tag": "Frequent"
    },
    {
        "source": "Delhi", "source_code": "NDLS",
        "destination": "Mumbai", "destination_code": "BCT",
        "distance": "1384 km", "duration": "15h 40m",
        "train_count": 4, "starting_fare": 1850,
        "tag": "Rajdhani"
    },
]

TRAVEL_CLASSES = [
    {"code": "All", "name": "All Classes"},
    {"code": "SL", "name": "Sleeper (SL)", "multiplier": 1.0, "reservation": 20},
    {"code": "3A", "name": "AC 3 Tier (3A)", "multiplier": 2.2, "reservation": 40},
    {"code": "2A", "name": "AC 2 Tier (2A)", "multiplier": 3.4, "reservation": 50},
    {"code": "1A", "name": "AC First Class (1A)", "multiplier": 5.0, "reservation": 60},
    {"code": "CC", "name": "AC Chair Car (CC)", "multiplier": 1.8, "reservation": 40},
]


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate_tables(conn):
    """Safely apply columns if they don't already exist."""
    # Check trains columns
    train_cols = [r[1] for r in conn.execute("PRAGMA table_info(trains)").fetchall()]
    if "fare_base" not in train_cols:
        conn.execute("ALTER TABLE trains ADD COLUMN fare_base INTEGER NOT NULL DEFAULT 350")
    if "train_type" not in train_cols:
        conn.execute("ALTER TABLE trains ADD COLUMN train_type TEXT NOT NULL DEFAULT 'Superfast'")
    if "source_code" not in train_cols:
        conn.execute("ALTER TABLE trains ADD COLUMN source_code TEXT DEFAULT ''")
    if "destination_code" not in train_cols:
        conn.execute("ALTER TABLE trains ADD COLUMN destination_code TEXT DEFAULT ''")

    # Check bookings columns
    booking_cols = [r[1] for r in conn.execute("PRAGMA table_info(bookings)").fetchall()]
    if "travel_class" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN travel_class TEXT NOT NULL DEFAULT 'SL'")
    if "berth_pref" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN berth_pref TEXT NOT NULL DEFAULT 'Lower'")
    if "quota" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN quota TEXT NOT NULL DEFAULT 'General'")
    if "fare" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN fare INTEGER NOT NULL DEFAULT 350")
    if "user_id" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN user_id INTEGER DEFAULT NULL")
    conn.commit()


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS trains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            train_no TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            departure TEXT NOT NULL,
            arrival TEXT NOT NULL,
            duration TEXT NOT NULL,
            total_seats INTEGER NOT NULL DEFAULT 5,
            fare_base INTEGER NOT NULL DEFAULT 350,
            train_type TEXT NOT NULL DEFAULT 'Superfast',
            source_code TEXT DEFAULT '',
            destination_code TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pnr TEXT NOT NULL UNIQUE,
            passenger_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            gender TEXT NOT NULL,
            train_id INTEGER NOT NULL,
            journey_date TEXT NOT NULL,
            seat_no INTEGER,
            status TEXT NOT NULL CHECK(status IN ('CNF','WL','CANCELLED')),
            waitlist_position INTEGER,
            travel_class TEXT NOT NULL DEFAULT 'SL',
            berth_pref TEXT NOT NULL DEFAULT 'Lower',
            quota TEXT NOT NULL DEFAULT 'General',
            fare INTEGER NOT NULL DEFAULT 350,
            user_id INTEGER DEFAULT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY(train_id) REFERENCES trains(id)
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'passenger',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
    """)

    migrate_tables(conn)

    # Seed demo trains
    count = conn.execute("SELECT COUNT(*) FROM trains").fetchone()[0]
    if count == 0:
        demo_trains = [
            ("20607", "Vande Bharat Express", "Chennai", "Mysuru", "05:50", "12:20", "6h 30m", 5, 850, "Vande Bharat", "MAS", "MYS"),
            ("12627", "Karnataka Superfast Express", "Chennai", "Bengaluru", "20:30", "05:00", "8h 30m", 5, 380, "Superfast", "MAS", "SBC"),
            ("12605", "Pallavan Superfast Express", "Chennai", "Trichy", "15:45", "21:20", "5h 35m", 5, 350, "Superfast", "MAS", "TPJ"),
            ("20601", "Madurai Intercity SF Express", "Chennai", "Madurai", "07:00", "14:15", "7h 15m", 5, 420, "Intercity", "MAS", "MDU"),
            ("12675", "Kovai Superfast Express", "Chennai", "Coimbatore", "06:10", "14:05", "7h 55m", 5, 410, "Superfast", "MAS", "CBE"),
            ("16525", "Bengaluru City Express", "Bengaluru", "Mysuru", "08:15", "10:45", "2h 30m", 5, 190, "Express", "SBC", "MYS"),
            ("16127", "Guruvayur Express Demo", "Chennai", "Katpadi", "06:00", "08:30", "2h 30m", 5, 160, "Express", "MAS", "KPD"),
            ("12952", "Mumbai Rajdhani Express", "Delhi", "Mumbai", "16:55", "08:35", "15h 40m", 5, 1850, "Rajdhani", "NDLS", "BCT"),
            ("12640", "Brindavan Superfast Express", "Bengaluru", "Chennai", "15:10", "21:05", "5h 55m", 5, 380, "Superfast", "SBC", "MAS"),
        ]
        conn.executemany("""
            INSERT INTO trains (train_no,name,source,destination,departure,arrival,duration,total_seats,fare_base,train_type,source_code,destination_code)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, demo_trains)
    else:
        # Update station codes if empty
        conn.execute("UPDATE trains SET source_code='MAS' WHERE source='Chennai' AND (source_code IS NULL OR source_code='')")
        conn.execute("UPDATE trains SET source_code='SBC' WHERE source='Bengaluru' AND (source_code IS NULL OR source_code='')")
        conn.execute("UPDATE trains SET destination_code='SBC' WHERE destination='Bengaluru' AND (destination_code IS NULL OR destination_code='')")
        conn.execute("UPDATE trains SET destination_code='MYS' WHERE destination='Mysuru' AND (destination_code IS NULL OR destination_code='')")
        conn.execute("UPDATE trains SET destination_code='TPJ' WHERE destination='Trichy' AND (destination_code IS NULL OR destination_code='')")
        conn.execute("UPDATE trains SET destination_code='MDU' WHERE destination='Madurai' AND (destination_code IS NULL OR destination_code='')")

    # Seed demo users if not present
    user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        demo_pass_hash = generate_password_hash("demo123")
        admin_pass_hash = generate_password_hash("admin123")
        conn.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        """, ("passenger", "passenger@railway.demo", demo_pass_hash, "Suresh Kumar", "passenger"))
        conn.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, ?)
        """, ("admin", "admin@railway.demo", admin_pass_hash, "System Admin", "admin"))

    conn.commit()
    conn.close()


def clean_station_name(query):
    """Extract clean city name from inputs like 'Chennai (MAS)' or 'chennai'."""
    if not query:
        return ""
    q = query.strip()
    if "(" in q:
        q = q.split("(")[0].strip()
    for s in STATIONS:
        if q.lower() == s["city"].lower() or q.lower() == s["code"].lower() or q.lower() == s["name"].lower():
            return s["city"]
    return q


def calculate_fare(base_fare, travel_class="SL", quota="General"):
    multipliers = {"SL": 1.0, "3A": 2.2, "2A": 3.4, "1A": 5.0, "CC": 1.8}
    mult = multipliers.get(travel_class, 1.0)
    base = int(base_fare * mult)
    reservation = 40 if "A" in travel_class else 20
    superfast = 45
    tatkal_extra = 150 if quota == "Tatkal" else 0
    total = base + reservation + superfast + tatkal_extra
    return {
        "base": base,
        "reservation": reservation,
        "superfast": superfast,
        "tatkal": tatkal_extra,
        "total": total,
    }


def generate_pnr(conn):
    """Generate 10-character unique Indian Railways style PNR."""
    alphabet = string.ascii_uppercase + string.digits
    while True:
        pnr = "RR" + "".join(secrets.choice(alphabet) for _ in range(8))
        if not conn.execute("SELECT 1 FROM bookings WHERE pnr=?", (pnr,)).fetchone():
            return pnr


def train_seat_array(conn, train_id, journey_date, total_seats):
    """Array/list: index 0 represents seat 1; occupied seats marked True."""
    seats = [False] * total_seats
    rows = conn.execute("""
        SELECT seat_no FROM bookings
        WHERE train_id=? AND journey_date=? AND status='CNF' AND seat_no IS NOT NULL
    """, (train_id, journey_date)).fetchall()
    for row in rows:
        idx = row["seat_no"] - 1
        if 0 <= idx < len(seats):
            seats[idx] = True
    return seats


def get_waitlist_queue(conn, train_id, journey_date):
    """Rebuild a FIFO queue from persisted waitlisted records in creation order."""
    q = Queue()
    rows = conn.execute("""
        SELECT id, pnr, passenger_name, travel_class, created_at FROM bookings
        WHERE train_id=? AND journey_date=? AND status='WL'
        ORDER BY created_at ASC, id ASC
    """, (train_id, journey_date)).fetchall()
    for row in rows:
        q.enqueue(dict(row))
    return q


def promote_waitlisted(conn, train_id, journey_date, freed_seat):
    """FIFO Queue promotion: dequeues first waitlist passenger and awards freed seat."""
    queue = get_waitlist_queue(conn, train_id, journey_date)
    passenger = queue.dequeue()
    if passenger:
        conn.execute("""
            UPDATE bookings SET status='CNF', seat_no=?, waitlist_position=NULL
            WHERE id=? AND status='WL'
        """, (freed_seat, passenger["id"]))
        # Re-number remaining waitlisted passengers
        remaining = conn.execute("""
            SELECT id FROM bookings WHERE train_id=? AND journey_date=? AND status='WL'
            ORDER BY created_at ASC, id ASC
        """, (train_id, journey_date)).fetchall()
        for pos, row in enumerate(remaining, start=1):
            conn.execute("UPDATE bookings SET waitlist_position=? WHERE id=?", (pos, row["id"]))
        ACTION_HISTORY.push(f"Auto-Promoted {passenger['passenger_name']} ({passenger['pnr']}) to Seat {freed_seat}")
        return passenger
    return None


@app.context_processor
def inject_globals():
    conn = get_db()
    user = None
    if "user_id" in session:
        user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    conn.close()
    return {
        "current_user": user,
        "stations": STATIONS,
        "station_cities": [s["city"] for s in STATIONS],
        "popular_routes": POPULAR_ROUTES,
        "travel_classes": TRAVEL_CLASSES,
        "today": date.today().isoformat(),
    }


# ==============================
# ROUTES
# ==============================

@app.route("/")
def index():
    conn = get_db()
    featured_trains = conn.execute("SELECT * FROM trains ORDER BY train_no LIMIT 6").fetchall()
    stats = {
        "trains": conn.execute("SELECT COUNT(*) FROM trains").fetchone()[0],
        "confirmed": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='CNF'").fetchone()[0],
        "waitlist": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='WL'").fetchone()[0],
        "bookings": conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
    }
    conn.close()
    return render_template("index.html", trains=featured_trains, stats=stats)


@app.route("/trains")
def trains():
    raw_source = request.args.get("source", "").strip()
    raw_destination = request.args.get("destination", "").strip()
    source = clean_station_name(raw_source)
    destination = clean_station_name(raw_destination)
    journey_date = request.args.get("journey_date", date.today().isoformat())
    travel_class = request.args.get("travel_class", "All").strip()
    quota = request.args.get("quota", "General").strip()

    conn = get_db()
    rows = conn.execute("SELECT * FROM trains ORDER BY train_no").fetchall()
    results = []
    for train in rows:
        if source and train["source"].lower() != source.lower():
            continue
        if destination and train["destination"].lower() != destination.lower():
            continue
        seats = train_seat_array(conn, train["id"], journey_date, train["total_seats"])
        avail_count = seats.count(False)
        train_dict = dict(train)
        train_dict["available"] = avail_count
        train_dict["fare_details"] = calculate_fare(train["fare_base"], travel_class if travel_class != "All" else "SL", quota)
        results.append(train_dict)
    conn.close()

    # Route recommendation using Graph BFS if direct search yielded no trains
    suggested_path = []
    if not results and source and destination:
        suggested_path = GRAPH.bfs(source, destination)

    return render_template(
        "trains.html",
        trains=results,
        source=source,
        destination=destination,
        journey_date=journey_date,
        travel_class=travel_class,
        quota=quota,
        suggested_path=suggested_path
    )


@app.route("/book", methods=["GET", "POST"])
def book():
    conn = get_db()
    if request.method == "POST":
        name = request.form.get("passenger_name", "").strip()
        gender = request.form.get("gender", "").strip()
        journey_date = request.form.get("journey_date", "")
        travel_class = request.form.get("travel_class", "SL").strip()
        berth_pref = request.form.get("berth_pref", "Lower").strip()
        quota = request.form.get("quota", "General").strip()

        try:
            age = int(request.form.get("age", "0"))
            train_id = int(request.form.get("train_id", "0"))
        except ValueError:
            age, train_id = 0, 0

        train = conn.execute("SELECT * FROM trains WHERE id=?", (train_id,)).fetchone()

        if not name or not gender or not journey_date or not train or not (1 <= age <= 120):
            conn.close()
            flash("Please provide valid passenger details and select an available train.", "error")
            return redirect(url_for("book", train_id=train_id, journey_date=journey_date))

        # Check journey date is not in past
        if journey_date < date.today().isoformat():
            conn.close()
            flash("Journey date cannot be in the past.", "error")
            return redirect(url_for("book", train_id=train_id))

        fare_calc = calculate_fare(train["fare_base"], travel_class, quota)
        fare_total = fare_calc["total"]

        # Seat allocation using Python list (Array representation)
        seats = train_seat_array(conn, train_id, journey_date, train["total_seats"])
        free_seat = next((i + 1 for i, occupied in enumerate(seats) if not occupied), None)
        pnr = generate_pnr(conn)

        if free_seat is not None:
            status = "CNF"
            seat_no = free_seat
            waitlist_position = None
            action_desc = f"Confirmed booking for {name} ({pnr}) on Seat S1-{seat_no}"
        else:
            # All seats occupied -> FIFO Queue Waitlist
            queue = get_waitlist_queue(conn, train_id, journey_date)
            queue.enqueue({"passenger_name": name})
            status = "WL"
            seat_no = None
            waitlist_position = len(queue)
            action_desc = f"Waitlist booking for {name} ({pnr}) as WL{waitlist_position}"

        user_id = session.get("user_id")
        conn.execute("""
            INSERT INTO bookings (
                pnr, passenger_name, age, gender, train_id, journey_date,
                seat_no, status, waitlist_position, travel_class, berth_pref,
                quota, fare, user_id
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            pnr, name, age, gender, train_id, journey_date,
            seat_no, status, waitlist_position, travel_class, berth_pref,
            quota, fare_total, user_id
        ))
        conn.commit()
        ACTION_HISTORY.push(action_desc)
        conn.close()

        flash(f"Booking created successfully! Your PNR is {pnr}.", "success")
        return redirect(url_for("ticket", pnr=pnr))

    # GET request: pre-populate train and date if provided
    selected_train_id = request.args.get("train_id", type=int)
    preselected_date = request.args.get("journey_date", date.today().isoformat())
    preselected_class = request.args.get("travel_class", "SL")
    preselected_quota = request.args.get("quota", "General")

    train_rows = conn.execute("SELECT * FROM trains ORDER BY train_no").fetchall()
    selected_train = None
    if selected_train_id:
        selected_train = conn.execute("SELECT * FROM trains WHERE id=?", (selected_train_id,)).fetchone()

    conn.close()
    return render_template(
        "book.html",
        trains=train_rows,
        selected_train=selected_train,
        preselected_date=preselected_date,
        preselected_class=preselected_class,
        preselected_quota=preselected_quota
    )


@app.route("/ticket/<pnr>")
def ticket(pnr):
    conn = get_db()
    row = conn.execute("""
        SELECT b.*, t.train_no, t.name AS train_name, t.source, t.destination,
               t.departure, t.arrival, t.duration, t.source_code, t.destination_code
        FROM bookings b JOIN trains t ON b.train_id=t.id WHERE b.pnr=?
    """, (pnr.upper().strip(),)).fetchone()
    conn.close()
    if not row:
        flash(f"PNR '{pnr}' not found. Please verify the 10-character code.", "error")
        return redirect(url_for("pnr_status"))
    return render_template("ticket.html", ticket=row)


@app.route("/pnr", methods=["GET", "POST"])
def pnr_status():
    if request.method == "POST":
        pnr = request.form.get("pnr", "").strip().upper()
        if not pnr:
            flash("Please enter a valid PNR number.", "error")
            return redirect(url_for("pnr_status"))
        return redirect(url_for("ticket", pnr=pnr))

    # Fetch recent active bookings to show as sample demo chips
    conn = get_db()
    sample_pnrs = conn.execute("""
        SELECT pnr, passenger_name, status FROM bookings
        ORDER BY id DESC LIMIT 5
    """).fetchall()
    conn.close()
    return render_template("pnr.html", sample_pnrs=sample_pnrs)


@app.route("/cancel", methods=["GET", "POST"])
def cancel():
    conn = get_db()
    if request.method == "POST":
        pnr = request.form.get("pnr", "").strip().upper()
        booking = conn.execute("SELECT * FROM bookings WHERE pnr=?", (pnr,)).fetchone()
        if not booking:
            conn.close()
            flash(f"PNR '{pnr}' was not found in the reservation records.", "error")
            return redirect(url_for("cancel"))

        if booking["status"] == "CANCELLED":
            conn.close()
            flash(f"Ticket with PNR '{pnr}' has already been cancelled.", "warning")
            return redirect(url_for("ticket", pnr=pnr))

        old_status = booking["status"]
        freed_seat = booking["seat_no"]

        # Cancel current ticket
        conn.execute("""
            UPDATE bookings SET status='CANCELLED', seat_no=NULL, waitlist_position=NULL
            WHERE id=?
        """, (booking["id"],))

        promoted = None
        # If cancelled ticket was confirmed, automatically promote FIFO waitlist passenger
        if old_status == "CNF" and freed_seat is not None:
            promoted = promote_waitlisted(conn, booking["train_id"], booking["journey_date"], freed_seat)

        # Re-number remaining waitlisted passengers if waitlisted ticket was cancelled
        remaining = conn.execute("""
            SELECT id FROM bookings WHERE train_id=? AND journey_date=? AND status='WL'
            ORDER BY created_at ASC, id ASC
        """, (booking["train_id"], booking["journey_date"])).fetchall()
        for pos, row in enumerate(remaining, start=1):
            conn.execute("UPDATE bookings SET waitlist_position=? WHERE id=?", (pos, row["id"]))

        conn.commit()
        ACTION_HISTORY.push(f"Cancelled ticket {pnr} ({booking['passenger_name']})")
        conn.close()

        if promoted:
            flash(
                f"Ticket {pnr} cancelled. Waitlist passenger '{promoted['passenger_name']}' was automatically promoted to Seat S1-{freed_seat}!",
                "success"
            )
        else:
            flash(f"Ticket {pnr} has been cancelled successfully.", "success")
        return redirect(url_for("ticket", pnr=pnr))

    # GET request with optional PNR lookup preview
    preview_pnr = request.args.get("pnr", "").strip().upper()
    preview_booking = None
    if preview_pnr:
        preview_booking = conn.execute("""
            SELECT b.*, t.train_no, t.name AS train_name, t.source, t.destination,
                   t.departure, t.arrival
            FROM bookings b JOIN trains t ON b.train_id=t.id WHERE b.pnr=?
        """, (preview_pnr,)).fetchone()
    conn.close()
    return render_template("cancel.html", preview=preview_booking, preview_pnr=preview_pnr)


@app.route("/charts")
def charts():
    """Visual seat availability matrix and real-time waitlist queue."""
    conn = get_db()
    train_rows = conn.execute("SELECT * FROM trains ORDER BY train_no").fetchall()

    train_id = request.args.get("train_id", type=int)
    journey_date = request.args.get("journey_date", date.today().isoformat())

    if not train_id and train_rows:
        train_id = train_rows[0]["id"]

    selected_train = conn.execute("SELECT * FROM trains WHERE id=?", (train_id,)).fetchone() if train_id else None

    seats_data = []
    waitlist_data = []

    if selected_train:
        total_seats = selected_train["total_seats"]
        confirmed_bookings = conn.execute("""
            SELECT seat_no, passenger_name, pnr, travel_class, gender, age
            FROM bookings WHERE train_id=? AND journey_date=? AND status='CNF'
        """, (train_id, journey_date)).fetchall()

        seat_map = {row["seat_no"]: dict(row) for row in confirmed_bookings}

        berth_types = ["Lower", "Middle", "Upper", "Side Lower", "Side Upper"]
        for s in range(1, total_seats + 1):
            is_occupied = s in seat_map
            seats_data.append({
                "seat_no": s,
                "is_occupied": is_occupied,
                "berth_type": berth_types[(s - 1) % len(berth_types)],
                "passenger": seat_map.get(s),
            })

        waitlist_rows = conn.execute("""
            SELECT waitlist_position, passenger_name, pnr, travel_class, created_at
            FROM bookings WHERE train_id=? AND journey_date=? AND status='WL'
            ORDER BY waitlist_position ASC, created_at ASC
        """, (train_id, journey_date)).fetchall()
        waitlist_data = [dict(w) for w in waitlist_rows]

    conn.close()
    return render_template(
        "charts.html",
        trains=train_rows,
        selected_train=selected_train,
        journey_date=journey_date,
        seats_data=seats_data,
        waitlist_data=waitlist_data,
    )


@app.route("/dashboard")
def dashboard():
    conn = get_db()
    total_rev_row = conn.execute("SELECT SUM(fare) FROM bookings WHERE status='CNF'").fetchone()
    total_revenue = total_rev_row[0] if total_rev_row and total_rev_row[0] else 0

    stats = {
        "trains": conn.execute("SELECT COUNT(*) FROM trains").fetchone()[0],
        "bookings": conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],
        "confirmed": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='CNF'").fetchone()[0],
        "waitlist": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='WL'").fetchone()[0],
        "cancelled": conn.execute("SELECT COUNT(*) FROM bookings WHERE status='CANCELLED'").fetchone()[0],
        "revenue": total_revenue,
    }
    latest = conn.execute("""
        SELECT b.*, t.train_no, t.name AS train_name, t.source, t.destination
        FROM bookings b JOIN trains t ON b.train_id=t.id
        ORDER BY b.id DESC LIMIT 15
    """).fetchall()
    conn.close()
    return render_template("dashboard.html", stats=stats, latest=latest, actions=ACTION_HISTORY.items())


@app.route("/data-structures")
def data_structures():
    sample_path = GRAPH.bfs("Chennai", "Madurai")
    return render_template(
        "data_structures.html",
        stations=sorted(GRAPH.adjacency.keys()),
        sample_path=sample_path,
        actions=ACTION_HISTORY.items()
    )


# ==============================
# AUTHENTICATION
# ==============================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        user = conn.execute("""
            SELECT * FROM users WHERE username=? OR email=?
        """, (identifier, identifier)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            ACTION_HISTORY.push(f"User login: {user['username']}")
            flash(f"Welcome back, {user['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username/email or password.", "error")
            return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/demo-login/<role>")
def demo_login(role):
    """1-Click Demo Login helper for interviewers / recruiters."""
    target_username = "admin" if role == "admin" else "passenger"
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (target_username,)).fetchone()
    conn.close()
    if user:
        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        ACTION_HISTORY.push(f"Quick Demo Login as {user['username']} ({user['role']})")
        flash(f"Logged in as Demo {user['role'].title()} ({user['username']})", "success")
    return redirect(url_for("dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not full_name or not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect(url_for("register"))

        conn = get_db()
        existing = conn.execute("SELECT 1 FROM users WHERE username=? OR email=?", (username, email)).fetchone()
        if existing:
            conn.close()
            flash("Username or email already registered.", "error")
            return redirect(url_for("register"))

        pwd_hash = generate_password_hash(password)
        conn.execute("""
            INSERT INTO users (username, email, password_hash, full_name, role)
            VALUES (?, ?, ?, ?, 'passenger')
        """, (username, email, pwd_hash, full_name))
        conn.commit()
        user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()

        session["user_id"] = user_id
        session["username"] = username
        session["role"] = "passenger"
        ACTION_HISTORY.push(f"New user registered: {username}")
        flash(f"Account created successfully! Welcome, {full_name}.", "success")
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.route("/logout")
def logout():
    name = session.pop("username", "User")
    session.pop("user_id", None)
    session.pop("role", None)
    ACTION_HISTORY.push(f"User logged out: {name}")
    flash("You have been signed out.", "info")
    return redirect(url_for("index"))


# ==============================
# APIS & CONTROLS
# ==============================

@app.route("/api/route")
def api_route():
    source = request.args.get("source", "").strip()
    destination = request.args.get("destination", "").strip()
    path = GRAPH.bfs(source, destination)
    if not path:
        return jsonify({"found": False, "message": f"No direct or connected route found between {source} and {destination} in demo graph."}), 404
    return jsonify({
        "found": True,
        "path": path,
        "algorithm": "Breadth-First Search (BFS)",
        "stations_count": len(path),
        "hops": len(path) - 1
    })


@app.route("/api/seats")
def api_seats():
    train_id = request.args.get("train_id", type=int)
    journey_date = request.args.get("journey_date", date.today().isoformat())
    if not train_id:
        return jsonify({"error": "train_id is required"}), 400
    conn = get_db()
    train = conn.execute("SELECT * FROM trains WHERE id=?", (train_id,)).fetchone()
    if not train:
        conn.close()
        return jsonify({"error": "train not found"}), 404
    seats = train_seat_array(conn, train_id, journey_date, train["total_seats"])
    queue = get_waitlist_queue(conn, train_id, journey_date)
    conn.close()
    return jsonify({
        "train_no": train["train_no"],
        "name": train["name"],
        "total_seats": train["total_seats"],
        "available": seats.count(False),
        "occupied": seats.count(True),
        "waitlist_count": len(queue),
        "seat_array": seats
    })


@app.route("/demo/reset", methods=["POST"])
def reset_demo():
    conn = get_db()
    conn.execute("DELETE FROM bookings")
    conn.commit()
    conn.close()
    ACTION_HISTORY.push("System demo reset: cleared all booking records")
    flash("Demo bookings have been reset. Train timetables and user records are preserved.", "success")
    return redirect(url_for("dashboard"))


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


init_db()

if __name__ == "__main__":
    app.run(debug=True)
