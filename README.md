# Indian Railways Reservation System

A recruitment-ready, modern full-stack web application designed with the authentic visual language of Indian Railways and IRCTC. Built with **Python 3.14, Flask, SQLite3, HTML5, CSS3, and JavaScript**, showcasing real-world data structures and algorithmic problem-solving.

---

## 📸 Visual Design Highlights

- **Scenic Railway Landscape Hero**: High-definition Indian Railways train journey through lush Western Ghats mountain viaducts.
- **Floating Booking Desk**: Crisp white IRCTC-inspired reservation panel with autocomplete station search, 1-click station swap, travel class selectors, and journey date filters.
- **Official ERS E-Ticket Slip**: Clean Electronic Reservation Slip with unique 10-character PNR, passenger allocation matrix, status badges (`CNF`, `WL`, `CANCELLED`), and print support.
- **Interactive Coach S1 Charts**: 2D coach vacancy grid and live FIFO waitlist queue flow visualizer.
- **Data Structures Playground**: Interactive Graph BFS route finder with hop indicators.
- **User Authentication**: Secure session management and password hashing via Werkzeug, complete with 1-click Demo Logins.

---

## 🛠️ Data Structures Implemented

| Data Structure | How the System Uses It | Time Complexity |
|---|---|---|
| **FIFO Queue (`collections.deque`)** | Manages waitlisted passengers in arrival order; promotes first waitlisted passenger on seat cancellation | **O(1)** Enqueue / Dequeue |
| **Hash Map / Dictionary (`dict`)** | Fast O(1) PNR and station code retrieval; maps unique ticket identifiers to booking records | **O(1)** Average Lookup |
| **Graph + BFS (`RailwayGraph`)** | Adjacency-list network of stations; Breadth-First Search finds the route with minimum stops | **O(V + E)** Traversal |
| **Array / Python List** | Boolean array of coach berths (`seats = [False] * total_seats`) for conflict-free seat allocation | **O(B)** Scan |
| **Stack (`LIFO`)** | Records in-memory recent operations feed (bookings, cancellations, promotions), rendering newest on top | **O(1)** Push / Pop |

---

## 🚀 Running the Project

### Option A: Direct Python Command
```powershell
# From the inner project directory:
cd railway_reservation_python
python app.py
```

### Option B: Quick Windows Batch Launcher
Double-click `run.bat` in the project root directory.

### Option C: NPM Convenience Script
```bash
npm start
# or
npm run dev
```

Visit: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

---

## 🧪 Running the Automated Test Suite

```bash
python -m unittest discover tests
```
*Executes all 10 unit and integration tests covering FIFO queue promotion, 5-seat capacity limits, WL1 assignment, cancellation auto-promotion, and Graph BFS API in ~0.5s.*

---

## 🎯 3-Minute Recruitment / College Demo Script

1. **Homepage Hero**: Show the scenic Indian Railways landscape and the floating reservation panel. Demonstrate the station swap button and station autocomplete (`Chennai (MAS)` ➔ `Bengaluru (SBC)`).
2. **Find Trains**: Search trains to show departure/arrival timelines, class fare chips (`SL`, `3A`, `2A`, `1A`), and seat availability indicators.
3. **Interactive Booking**: Click **Book Ticket**. Notice the real-time calculated fare breakdown on the right-hand panel. Book 5 passengers to completely fill Coach S1 (5/5 seats confirmed).
4. **Waitlist Demonstration**: Book a 6th passenger on the same train. The system detects zero free seats in the array and assigns **WL 1** via the FIFO Queue.
5. **Seat Charts View**: Open **Charts / Vacancy** to show the 2D Coach S1 layout (all 5 seats occupied) and the live FIFO Waitlist Queue showing Passenger 6 at the head of the queue.
6. **Automatic Promotion**: Open **Cancel Ticket** and cancel Seat 1. The FIFO Queue instantly calls `queue.dequeue()` to promote Passenger 6 to **Confirmed (Seat 1)**!
7. **Graph BFS Route Visualizer**: Open **Data Structures** and run the interactive BFS tool from Chennai to Madurai to watch the computed station path and complexity breakdown.
8. **Dashboard & History**: Open **Dashboard** to see live SQLite metrics, the revenue counter, and the LIFO Stack recent actions feed.

---

> **Academic Disclaimer:** This is an educational recruitment and college project demonstration utilizing sample data. It is not connected to Indian Railways or IRCTC and does not create valid travel tickets.
