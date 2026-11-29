import unittest
import os
from datetime import date

# Ensure test DB environment is configured
os.environ["RAILWAY_DB"] = os.path.join(os.path.dirname(__file__), "test_railway.db")

from app import app, init_db, get_db


class RailwaySystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        app.config["WTF_CSRF_ENABLED"] = False
        init_db()

    @classmethod
    def tearDownClass(cls):
        db_path = os.environ["RAILWAY_DB"]
        if os.path.exists(db_path):
            try:
                os.remove(db_path)
            except Exception:
                pass

    def setUp(self):
        self.client = app.test_client()
        # Reset bookings for test isolation
        conn = get_db()
        conn.execute("DELETE FROM bookings")
        conn.commit()
        conn.close()

    def test_homepage_loads(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Indian Railways", resp.data)
        self.assertIn(b"SAFETY", resp.data)

    def test_find_trains(self):
        resp = self.client.get("/trains")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Karnataka Superfast Express", resp.data)

    def test_booking_and_waitlist_promotion_flow(self):
        """
        Critical recruitment flow:
        1. Book 5 seats (capacity = 5) -> all receive CNF.
        2. Book 6th passenger -> receives WL (position 1).
        3. Cancel one CNF ticket -> 6th passenger automatically promoted to CNF!
        """
        conn = get_db()
        train = conn.execute("SELECT id FROM trains LIMIT 1").fetchone()
        train_id = train["id"]
        conn.close()

        journey_date = date.today().isoformat()
        confirmed_pnrs = []

        # 1. Book 5 passengers
        for i in range(1, 6):
            resp = self.client.post("/book", data={
                "passenger_name": f"Passenger {i}",
                "age": 25 + i,
                "gender": "Male",
                "train_id": train_id,
                "journey_date": journey_date,
                "travel_class": "SL",
                "quota": "General",
                "berth_pref": "Lower"
            }, follow_redirects=True)
            self.assertEqual(resp.status_code, 200)

        # Check all 5 are CNF
        conn = get_db()
        cnf_count = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE train_id=? AND journey_date=? AND status='CNF'",
            (train_id, journey_date)
        ).fetchone()[0]
        self.assertEqual(cnf_count, 5)

        first_pnr = conn.execute(
            "SELECT pnr FROM bookings WHERE train_id=? AND journey_date=? AND seat_no=1",
            (train_id, journey_date)
        ).fetchone()[0]
        conn.close()

        # 2. Book 6th passenger -> must receive WL1
        resp = self.client.post("/book", data={
            "passenger_name": "Waitlisted Passenger",
            "age": 30,
            "gender": "Female",
            "train_id": train_id,
            "journey_date": journey_date,
            "travel_class": "SL",
            "quota": "General",
            "berth_pref": "Lower"
        }, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"WAITLIST", resp.data)

        conn = get_db()
        wl_row = conn.execute(
            "SELECT pnr, status, waitlist_position FROM bookings WHERE passenger_name='Waitlisted Passenger'",
        ).fetchone()
        self.assertEqual(wl_row["status"], "WL")
        self.assertEqual(wl_row["waitlist_position"], 1)
        wl_pnr = wl_row["pnr"]
        conn.close()

        # 3. Cancel the first confirmed ticket
        resp = self.client.post("/cancel", data={"pnr": first_pnr}, follow_redirects=True)
        self.assertEqual(resp.status_code, 200)

        # 4. Verify Waitlisted Passenger is now promoted to CNF on Seat 1!
        conn = get_db()
        promoted_row = conn.execute(
            "SELECT status, seat_no, waitlist_position FROM bookings WHERE pnr=?",
            (wl_pnr,)
        ).fetchone()
        self.assertEqual(promoted_row["status"], "CNF")
        self.assertEqual(promoted_row["seat_no"], 1)
        self.assertIsNone(promoted_row["waitlist_position"])
        conn.close()

    def test_pnr_status_lookup(self):
        resp = self.client.get("/pnr")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Check Ticket Status", resp.data)

    def test_charts_view(self):
        resp = self.client.get("/charts")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Coach S1 Layout", resp.data)

    def test_api_route_bfs(self):
        resp = self.client.get("/api/route?source=Chennai&destination=Madurai")
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertTrue(data["found"])
        self.assertIn("Madurai", data["path"])

    def test_demo_login(self):
        resp = self.client.get("/demo-login/passenger", follow_redirects=True)
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Logged in as Demo Passenger", resp.data)


if __name__ == "__main__":
    unittest.main()
