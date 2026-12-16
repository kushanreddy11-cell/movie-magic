import os, uuid, json
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__, template_folder="app/templates", static_folder="app/static")
app.secret_key = os.getenv("SECRET_KEY", "movie-magic-secret-change-in-prod")

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
USERS_TABLE = os.getenv("USERS_TABLE", "mm_users")
MOVIES_TABLE = os.getenv("MOVIES_TABLE", "mm_movies")
BOOKINGS_TABLE = os.getenv("BOOKINGS_TABLE", "mm_bookings")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")

# ---------- AWS connections (boto3) ----------
# On EC2, credentials come from the IAM Role automatically.
# Locally, they come from your AWS account key / `aws configure`.
dynamodb = sns = None
try:
    import boto3
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    # verify tables exist; if not, fall back to local mode
    dynamodb.meta.client.list_tables()["TableNames"]
    if USERS_TABLE not in dynamodb.meta.client.list_tables()["TableNames"]:
        raise RuntimeError("tables not created yet - run setup_aws.py")
    sns = boto3.client("sns", region_name=AWS_REGION)
    print("Connected to DynamoDB:", AWS_REGION)
except Exception as e:
    print(f"AWS not ready ({e}) -> running in LOCAL mode with sample data")
    dynamodb = None

# ---------- Local fallback data (only used before AWS setup) ----------
SEED_MOVIES = [
    {"movie_id":"m1","title":"Avengers: Doomsday","genre":"Sci-Fi / Action","location":"Mumbai","language":"English","duration":"2h 48m","rating":"9.2","price":350,"showtime":"19:00 PM","release_date":"Now Showing","poster":"m1.jpg"},
    {"movie_id":"m2","title":"Dune: Part Three","genre":"Sci-Fi / Epic","location":"Mumbai","language":"English","duration":"2h 45m","rating":"8.8","price":320,"showtime":"21:00 PM","release_date":"Now Showing","poster":"m2.jpg"},
    {"movie_id":"m3","title":"The Batman","genre":"Crime / Action / Noir","location":"Mumbai","language":"English","duration":"2h 20m","rating":"8.9","price":300,"showtime":"18:00 PM","release_date":"Now Showing","poster":"m3.jpg"},
    {"movie_id":"m4","title":"Spider-Man: Brand New Day","genre":"Action / Adventure","location":"Mumbai","language":"English","duration":"2h 10m","rating":"8.4","price":280,"showtime":"18:00 PM","release_date":"Now Showing","poster":"m4.jpg"},
    {"movie_id":"m5","title":"Avengers: Secret Wars","genre":"Sci-Fi / Superhero","location":"Mumbai","language":"English","duration":"2h 30m","rating":"8.5","price":330,"showtime":"19:30 PM","release_date":"Dec 18","poster":"m5.webp"},
    {"movie_id":"m6","title":"Ramayana: Part 1","genre":"Epic / Mythology","location":"Mumbai","language":"Hindi","duration":"3h 00m","rating":"9.0","price":300,"showtime":"18:30 PM","release_date":"Dec 20","poster":"m6.jpg"},
    {"movie_id":"m7","title":"The Odyssey","genre":"Adventure / Epic","location":"Mumbai","language":"English","duration":"3h 10m","rating":"8.7","price":310,"showtime":"20:00 PM","release_date":"Dec 22","poster":"m7.jpg"},
    {"movie_id":"m8","title":"Spirit","genre":"Action / Thriller","location":"Mumbai","language":"English","duration":"2h 05m","rating":"8.6","price":270,"showtime":"19:00 PM","release_date":"Dec 25","poster":"m8.jpg"}
]

# movie_id -> poster filename in static/images/posters/ (used for DynamoDB movies that may lack a poster field)
POSTER_MAP = {m["movie_id"]: m["poster"] for m in SEED_MOVIES}

local_users, local_bookings = {}, []

def table(name):
    return dynamodb.Table(name)

# ---------- Data helpers ----------
def get_user(email):
    if dynamodb:
        r = table(USERS_TABLE).get_item(Key={"email": email})
        return r.get("Item")
    return local_users.get(email)

def create_user(name, email, pw_hash):
    user = {"email": email, "name": name, "password_hash": pw_hash, "created_at": datetime.now(timezone.utc).isoformat()}
    if dynamodb: table(USERS_TABLE).put_item(Item=user)
    else: local_users[email] = user
    return user

def _with_poster(m):
    if m and not m.get("poster"):
        m = dict(m); m["poster"] = POSTER_MAP.get(m.get("movie_id"), "m1.jpg")
    return m

def list_movies(q="", genre="", location=""):
    if dynamodb:
        items = table(MOVIES_TABLE).scan()["Items"]
    else:
        items = SEED_MOVIES
    out = []
    for m in items:
        if q and q.lower() not in m["title"].lower(): continue
        if genre and m.get("genre") != genre: continue
        if location and m.get("location") != location: continue
        out.append(_with_poster(m))
    return out

def get_movie(mid):
    if dynamodb:
        return _with_poster(table(MOVIES_TABLE).get_item(Key={"movie_id": mid}).get("Item"))
    return _with_poster(next((m for m in SEED_MOVIES if m["movie_id"] == mid), None))

def get_booked_seats(mid):
    seats = set()
    if dynamodb:
        items = table(BOOKINGS_TABLE).scan()["Items"]
    else:
        items = local_bookings
    for b in items:
        if b["movie_id"] == mid:
            seats.update(b.get("seats", []))
    return list(seats)

def create_booking(booking):
    if dynamodb: table(BOOKINGS_TABLE).put_item(Item=booking)
    else: local_bookings.append(booking)

def user_bookings(email):
    if dynamodb:
        items = table(BOOKINGS_TABLE).scan()["Items"]
        return sorted([b for b in items if b["user_email"] == email], key=lambda x: x["created_at"], reverse=True)
    return sorted([b for b in local_bookings if b["user_email"] == email], key=lambda x: x["created_at"], reverse=True)

def send_confirmation_email(booking, user):
    """Milestone 3: publish to SNS topic -> confirmed email subscription receives it."""
    msg = (f"Booking Confirmed!\n\nHi {user['name']},\n"
           f"Movie: {booking['movie_title']}\nShowtime: {booking['showtime']}\n"
           f"Seats: {', '.join(booking['seats'])}\nTotal: Rs.{booking['total_amount']}\n"
           f"Booking ID: {booking['booking_id']}\n\nEnjoy the movie! - Movie Magic")
    if sns and SNS_TOPIC_ARN:
        try:
            sns.publish(TopicArn=SNS_TOPIC_ARN, Subject="Movie Magic - Booking Confirmed", Message=msg)
            print("SNS publish OK")
        except Exception as e:
            print("SNS publish failed:", e)
    else:
        print("--- SNS not configured, email would be:\n", msg)

# ---------- Routes ----------
@app.route("/")
def index():
    movies = list_movies(q=request.args.get("q",""), genre=request.args.get("genre",""), location=request.args.get("location",""))
    genres = ["Action","Comedy","Drama","Horror","Romance","Sci-Fi"]
    locations = ["Bangalore","Chennai","Hyderabad","Mumbai"]
    hero_movie = movies[0] if movies else None
    return render_template("index.html", movies=movies, hero_movie=hero_movie, genres=genres, locations=locations)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email, pw = request.form["name"], request.form["email"].lower().strip(), request.form["password"]
        if get_user(email):
            flash("Account already exists. Please login."); return redirect(url_for("login"))
        create_user(name, email, generate_password_hash(pw))
        flash("Registered successfully! Please login."); return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email, pw = request.form["email"].lower().strip(), request.form["password"]
        user = get_user(email)
        if user and check_password_hash(user["password_hash"], pw):
            session["email"], session["name"] = email, user["name"]
            return redirect(url_for("index"))
        flash("Invalid email or password")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("index"))

@app.route("/movie/<mid>")
def movie(mid):
    m = get_movie(mid)
    if not m: flash("Movie not found"); return redirect(url_for("index"))
    seats = [f"{row}{col}" for row in "ABCDEFGHIJ" for col in range(1,11)]
    return render_template("movie.html", movie=m, seats=seats, booked=get_booked_seats(mid))

@app.route("/book/<mid>", methods=["POST"])
def book(mid):
    if "email" not in session:
        flash("Please login to book tickets"); return redirect(url_for("login"))
    m = get_movie(mid)
    raw = request.form.getlist("seats")
    chosen = [s.strip() for v in raw for s in v.split(",") if s.strip()]
    if not chosen:
        flash("Please select at least one seat"); return redirect(url_for("movie", mid=mid))
    conflict = set(chosen) & set(get_booked_seats(mid))
    if conflict:
        flash(f"Seats already booked: {', '.join(sorted(conflict))}"); return redirect(url_for("movie", mid=mid))
    user = get_user(session["email"])
    tier_prices = {"A": 450, "B": 450, "C": 320, "D": 320, "E": 320, "F": 320, "G": 320}
    base_price = int(m.get("price", 250))
    subtotal = sum(tier_prices.get(s[0].upper(), base_price) for s in chosen)
    total_amount = subtotal + round(subtotal * 0.08)

    booking = {
        "booking_id": str(uuid.uuid4())[:8].upper(),
        "user_email": session["email"],
        "movie_id": mid,
        "movie_title": m["title"],
        "showtime": m.get("showtime", ""),
        "seats": chosen,
        "total_amount": total_amount,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    create_booking(booking)
    send_confirmation_email(booking, user)   # -> SNS
    flash(f"Booking confirmed! ID {booking['booking_id']} - confirmation sent via SNS email.")
    return redirect(url_for("ticket", bid=booking["booking_id"]))
    

@app.route("/my-bookings")
def my_bookings():
    if "email" not in session: return redirect(url_for("login"))
    return render_template("bookings.html", bookings=user_bookings(session["email"]))

@app.route("/ticket/<bid>")
def ticket(bid):
    if "email" not in session: return redirect(url_for("login"))
    bookings = user_bookings(session["email"])
    b = next((x for x in bookings if x["booking_id"] == bid), None)
    if not b: flash("Booking not found"); return redirect(url_for("my_bookings"))
    b = dict(b); b["poster"] = POSTER_MAP.get(b.get("movie_id"), "m1.jpg")
    return render_template("ticket.html", booking=b, user={"email":session["email"],"name":session.get("name","Guest")})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)