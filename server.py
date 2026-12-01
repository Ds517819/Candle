import os
import json
import hmac
import math
import time
import tempfile
import threading

from pathlib import Path
from datetime import datetime

from flask import Flask, request, jsonify, render_template

from gbm import generate_stocks


# ----- SERVER CONFIGURATION ----- #
'''
    This is the server configuration file for the GBM stock data generator.
    It sets up the Flask server, handles API requests, manages settings and stock data,
    and schedules daily stock generation using the server's local time.
'''
# create the Flask application and register routes on it
app = Flask(__name__)

HOST = "0.0.0.0"
PORT = 5000

# get the API token from environment variables
API_TOKEN = os.environ.get("GBM_API_TOKEN")

# ensure that the API token is set in the environment variables
if not API_TOKEN:
    raise RuntimeError("Set the GBM_API_TOKEN environment variable.")

# path to the settings and stock data JSON files
SETTINGS_FILE = Path(__file__).with_name("Settings.json")
STOCK_DATA_FILE = Path(__file__).with_name("StockData.json")
LEADERBOARD_FILE = Path(__file__).with_name("Leaderboard.json")

# leaderboard settings
LEADERBOARD_SIZE = 10        # top 10 shown on the website
MAX_LEADERBOARD_ENTRIES = 500 # max scores saved per day
MAX_NAME_LENGTH = 16

# fixed number of stock arrays and scheduler polling interval in seconds
NUM_SIMULATIONS = 3
SCHEDULER_INTERVAL = 1

# lock objects to ensure thread-safe access to settings and stock data
SETTINGS_LOCK = threading.RLock()
GENERATION_LOCK = threading.RLock()
LEADERBOARD_LOCK = threading.RLock()


# ----- DEFAULT SETTINGS ----- #
'''
    These are the default settings used when Settings.json does not exist.
'''
DEFAULT_SETTINGS = {
    "simulations": 3,       # fixed number of stocks
    "time_steps": 252,      # number of price changes per stock
    "time_frame": 1.0,      # total simulated time in years
    "initial_price": 100.0, # starting price of each stock
    "initial_balance": 10000.0, # starting balance of the player
    "drift": 0.05,          # expected annual growth rate
    "volatility": 0.20      # expected annual price fluctuation
}


# ----- JSON FILE MANAGEMENT ----- #
'''
    This section contains functions to read and write JSON files.
    Only saves when finished writing, preventing readers from seeing partially written JSON.
'''
# read a JSON file and convert its contents into Python objects
def read_json(file_path):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


# safely write JSON data by replacing the destination only after writing succeeds
def write_json(file_path, data):
    # create a temporary file in the same directory as the destination
    fd, temp_path = tempfile.mkstemp(
        dir=file_path.parent, suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(
                data, file, indent=4, allow_nan=False
            )
        # atomically replace the destination with the completed temporary file
        # (either they see the old file or the new file, never a partially written file)
        os.replace(temp_path, file_path)

    finally:
        # remove any temporary file left behind if writing fails
        if os.path.exists(temp_path):
            os.remove(temp_path)


# ----- LOAD SETTINGS ----- #
'''
    Loads saved GBM settings, creates defaults if needed, migrates older field names,
    and validates the settings before returning them.
'''

def load_settings():

    # acquire the settings lock before accessing saved settings
    with SETTINGS_LOCK:
        # create the settings file on first use
        if not SETTINGS_FILE.exists():
            save_settings(DEFAULT_SETTINGS)

        # get the saved settings from the JSON file
        settings = read_json(SETTINGS_FILE)

        # throw an error if the settings are not a dictionary
        if not isinstance(settings, dict):
            raise ValueError("Invalid settings format")

        # always use 3 simulations
        settings["simulations"] = NUM_SIMULATIONS
        # add initial balance if missing from older settings files
        if "initial_balance" not in settings:
            settings["initial_balance"] = DEFAULT_SETTINGS["initial_balance"]
            save_settings(settings)

        # check for errors
        errors = validate_settings(settings)
        if errors:
            raise ValueError("; ".join(errors))

        return settings


# ----- SAVE SETTINGS ----- #
'''
    Validates and saves GBM settings to Settings.json.
    The settings lock prevents concurrent settings updates within this process.
'''
def save_settings(settings):

    # acquire the settings lock before accessing saved settings
    with SETTINGS_LOCK:
        # check for errors before saving
        errors = validate_settings(settings)
        if errors:
            raise ValueError("; ".join(errors))

        # write the settings to the JSON file
        write_json(SETTINGS_FILE, settings)


# ----- AUTHENTICATION ----- #
'''
    Checks the administrator API token before requests to /api/settings.
    Player stock data and the website remain publicly accessible.
'''
@app.before_request 
def authenticate():
    # Only administrator settings require authentication.
    # Players can request stock data without the admin token.
    if request.path != "/api/settings":
        return

    # retrieve the bearer token supplied in the HTTP request
    token = request.headers.get("Authorization", "")

    expected = "Bearer " + API_TOKEN

    # compare tokens using a timing resistant comparison
    if not hmac.compare_digest(
        token.encode("utf-8"),
        expected.encode("utf-8")
    ):
        return jsonify({
            "success": False,
            "message": "Unauthorized access"
        }), 401


# ----- VALIDATE SETTINGS ----- #
'''
    Checks required fields, unexpected fields, data types and allowed ranges.
    Returns a list of validation errors, or an empty list if valid.
'''
def validate_settings(data):
    
    if not isinstance(data, dict):
        return ["Invalid settings format"]
    
    # use the default settings keys as the required JSON schema
    required_fields = list(DEFAULT_SETTINGS.keys())

    errors = []

    # check required fields
    for field in required_fields:
        if field not in data:
            errors.append(f"Missing required field: {field}")

    # check for unexpected fields
    for field in data:
        if field not in required_fields:
            errors.append(f"Unknown field: {field}")

    # stop before accessing fields if the JSON structure is incorrect
    if errors:
        return errors

    # integer validation
    integer_fields = {
        "simulations": (3, 3),
        "time_steps": (1, 10000)
    }

    for field, limits in integer_fields.items():
        value = data[field]
        
        if type(value) is not int:
            errors.append(f"{field} must be an integer")

        elif not limits[0] <= value <= limits[1]:
            errors.append(
                f"{field} must be between "
                f"{limits[0]} and {limits[1]}"
            )

    # decimal validation
    decimal_fields = {
        "initial_price": (0.000001, 1000000000),
        "initial_balance": (0.0, 1000000000),
        "drift": (-1.0, 1.0),
        "volatility": (0.0, 5.0),
        "time_frame": (0.1, 10000.0)
    }

    for field, limits in decimal_fields.items():
        value = data[field]

        if isinstance(value, bool) or not isinstance(
            value, (int, float)
        ): 
            errors.append(f"{field} must be a number")

        elif not limits[0] <= value <= limits[1]:
            errors.append(
                f"{field} must be between "
                f"{limits[0]} and {limits[1]}"
            )

        elif not math.isfinite(value):
            errors.append(f"{field} must be finite")

    return errors


# ----- GENERATE DAILY STOCK DATA ----- #
'''
    Generates three stock price arrays using the saved GBM settings.
    Stores the arrays, generation timestamp and settings in StockData.json.
'''

def generate_daily_stocks():

    # prevent simultaneous daily generation by threads in this server process
    with GENERATION_LOCK:

        print()
        print("=" * 45)
        print("[GBM] Generating daily stock data")
        print("=" * 45)

        # record the generation time in the server local time zone
        generation_time = datetime.now().astimezone()

        # load current GBM settings
        settings = load_settings()

        # generate all three stock arrays
        time_array, prices = generate_stocks(settings)

        # convert NumPy arrays into JSON lists
        stock_data = {
            "date": generation_time.date().isoformat(),
            "generated_at": generation_time.isoformat(),
            "settings": settings,
            "time": time_array.tolist(),
            "prices": prices.tolist()
        }

        # save generated data
        write_json(STOCK_DATA_FILE, stock_data)

        print("[GBM] Generation complete")
        print("[GBM] Date:", stock_data["date"])
        print("[GBM] Simulations:", prices.shape[0])
        print("[GBM] Points per stock:", prices.shape[1])
        print("[GBM] Array shape:", prices.shape)
        print("[GBM] Saved to:", STOCK_DATA_FILE)

        return stock_data


# ----- CHECK DAILY STOCK DATA ----- #
'''
    Reuses today's saved stock arrays if their date and fields are valid.
    Generates new arrays if the file is missing, outdated or fails these checks.
'''

def ensure_daily_stocks():

    # prevent simultaneous daily generation by threads in this server process
    with GENERATION_LOCK:

        # compare dates using the server local calendar date
        today = datetime.now().date().isoformat()

        if STOCK_DATA_FILE.exists():
            try:
                data = read_json(STOCK_DATA_FILE)
                # Check that the file contains today's data
                if (
                    data["date"] == today
                    and len(data["prices"]) == NUM_SIMULATIONS
                    and len(data["time"]) > 1
                    and all(
                        len(stock) == len(data["time"])
                        for stock in data["prices"]
                    )
                ):
                    return data

            except (OSError, ValueError, KeyError, TypeError):
                print("[GBM] Existing stock data is invalid")

        # generate if the file is missing or outdated
        return generate_daily_stocks()


# ----- MIDNIGHT SCHEDULER ----- #
'''
    Runs in a background thread and checks the server date every second.
    Ensures new stock data exists when the date changes and retries after errors.
'''

def run_scheduler():

    print("[Scheduler] Started")
    print("[Scheduler] Generation time: 12:00 AM")
    print("[Scheduler] Using server local time")

    # track the last date successfully checked by the scheduler
    last_date = None
    
    while True:
        try:
            current_date = datetime.now().date()
            # check if the server has entered a new day
            if current_date != last_date:
                ensure_daily_stocks()
                last_date = current_date
                
        except Exception as error:
            print("[Scheduler] Error:", error)

        # avoid continuously polling the clock and wasting CPU resources
        time.sleep(SCHEDULER_INTERVAL)


# ----- GET CURRENT SETTINGS ----- #
'''
    Handles GET /api/settings and returns the saved settings to the administrator.
    Returns HTTP 500 if the settings cannot be loaded.
'''
@app.route("/api/settings", methods=["GET"])
def get_settings():
    
    try:
        settings = load_settings()

        return jsonify({
            "success": True,
            "settings": settings
        })

    except (OSError, ValueError) as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


# ----- UPDATE SETTINGS ----- #
'''
    Handles PUT /api/settings, validates the submitted JSON and saves it.
    The saved settings are used the next time daily stock data is generated.
'''
@app.route("/api/settings", methods=["PUT"])
def update_settings():

    # parse the request body without raising an error for malformed JSON
    data = request.get_json(silent=True)

    if data is None:
        return jsonify({
            "success": False,
            "message": "Invalid JSON data"
        }), 400

    # validate submitted settings
    errors = validate_settings(data)

    if errors:
        return jsonify({
            "success": False,
            "errors": errors
        }), 400

    # convert decimal values to floats
    updated_settings = dict(data)

    for field in [
        "initial_price",
        "initial_balance",
        "drift",
        "volatility",
        "time_frame"
    ]:
        updated_settings[field] = float(
            updated_settings[field]
        )

    try:
        save_settings(updated_settings)

        print("[Settings] Settings updated successfully")
        print("[Settings] Changes apply at next midnight")

        return jsonify({
            "success": True,
            "message": "Settings updated successfully",
            "settings": updated_settings
        })

    except (OSError, ValueError) as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 500


# ----- GET DAILY STOCK DATA ----- #
'''
    Handles GET /api/stocks and returns today's stock arrays as JSON.
    The browser uses these arrays to build its graph locally.
'''

@app.route("/api/stocks", methods=["GET"])
def get_stocks():

    try:
        stock_data = ensure_daily_stocks()

        print("[Player] Stock data requested:",
              request.remote_addr)

        response = jsonify({
            "success": True,
            "data": stock_data
        })

        # Prevent the browser from caching old data
        response.headers["Cache-Control"] = "no-store"
        return response

    except Exception as error:
        print("[GBM] Error:", error)
        return jsonify({
            "success": False,
            "message": "Stock data unavailable"
        }), 503


# ----- LEADERBOARD ----- #
'''
    Saves player scores to Leaderboard.json, resets every day.
    Each name only keeps their best score.
'''

# load today's leaderboard (new one if it's from a different day)
def load_leaderboard():

    with LEADERBOARD_LOCK:
        today = datetime.now().date().isoformat()

        if LEADERBOARD_FILE.exists():
            try:
                data = read_json(LEADERBOARD_FILE)
                if data.get("date") == today and isinstance(data.get("scores"), list):
                    return data

            except (OSError, ValueError, AttributeError):
                print("[Leaderboard] Existing leaderboard is invalid, starting a new one")

        return {"date": today, "scores": []}


# get today's starting balance from the stock data
def todays_initial_balance():
    try:
        return float(ensure_daily_stocks()["settings"]["initial_balance"])
    except (OSError, ValueError, KeyError, TypeError):
        return float(DEFAULT_SETTINGS["initial_balance"])


# sort scores highest first and add profit/loss
def top_scores(leaderboard):
    scores = sorted(
        leaderboard["scores"],
        key=lambda entry: entry["score"],
        reverse=True
    )[:LEADERBOARD_SIZE]

    initial_balance = todays_initial_balance()

    results = []
    for entry in scores:
        profit = entry["score"] - initial_balance
        results.append({
            "name": entry["name"],
            "score": entry["score"],
            "profit": round(profit, 2),
            "profit_percent": round(profit / initial_balance * 100, 2) if initial_balance > 0 else 0.0
        })

    return results


# ----- GET LEADERBOARD ----- #
'''
    Handles GET /api/leaderboard and returns today's top scores.
'''
@app.route("/api/leaderboard", methods=["GET"])
def get_leaderboard():

    leaderboard = load_leaderboard()

    response = jsonify({
        "success": True,
        "date": leaderboard["date"],
        "scores": top_scores(leaderboard)
    })
    response.headers["Cache-Control"] = "no-store"
    return response


# ----- SUBMIT SCORE ----- #
'''
    Handles POST /api/leaderboard, checks the name and score then saves it.
'''
@app.route("/api/leaderboard", methods=["POST"])
def submit_score():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid JSON data"
        }), 400

    name = data.get("name")
    score = data.get("score")

    # check name
    if not isinstance(name, str):
        return jsonify({"success": False, "message": "Enter a name"}), 400

    # remove extra spaces
    name = " ".join(name.split())

    if not 1 <= len(name) <= MAX_NAME_LENGTH:
        return jsonify({
            "success": False,
            "message": f"Name must be 1 to {MAX_NAME_LENGTH} characters"
        }), 400

    # check score
    if (
        isinstance(score, bool)
        or not isinstance(score, (int, float))
        or not math.isfinite(score)
        or not 0 <= score <= 1e12
    ):
        return jsonify({"success": False, "message": "Invalid score"}), 400

    score = round(float(score), 2)

    with LEADERBOARD_LOCK:
        leaderboard = load_leaderboard()

        # only keep best score per name (not case sensitive)
        existing = next(
            (entry for entry in leaderboard["scores"]
             if entry["name"].lower() == name.lower()),
            None
        )

        if existing is None:
            leaderboard["scores"].append({
                "name": name,
                "score": score,
                "submitted_at": datetime.now().astimezone().isoformat()
            })

        elif score > existing["score"]:
            existing["name"] = name
            existing["score"] = score
            existing["submitted_at"] = datetime.now().astimezone().isoformat()

        # limit how many scores get saved
        leaderboard["scores"] = sorted(
            leaderboard["scores"],
            key=lambda entry: entry["score"],
            reverse=True
        )[:MAX_LEADERBOARD_ENTRIES]

        try:
            write_json(LEADERBOARD_FILE, leaderboard)
        except (OSError, ValueError) as error:
            print("[Leaderboard] Error:", error)
            return jsonify({
                "success": False,
                "message": "Unable to save score"
            }), 500

    # get player's rank
    rank = next(
        index + 1 for index, entry in enumerate(leaderboard["scores"])
        if entry["name"].lower() == name.lower()
    )

    print(f"[Leaderboard] {name}: {score} (rank {rank})")

    return jsonify({
        "success": True,
        "rank": rank,
        "scores": top_scores(leaderboard)
    })


# ----- SERVER STATUS ----- #
'''
    Handles GET /api/status and reports the server time, simulation count,
    and scheduled generation time.
'''

@app.route("/api/status", methods=["GET"])
def server_status():
    return jsonify({
        "success": True,
        "status": "online",
        "server_time": datetime.now().astimezone().isoformat(),
        "simulations": NUM_SIMULATIONS,
        "generation_time": "00:00"
    })


# ----- PLAYER WEBSITE ----- #
'''
    Returns a temporary response until the player
    website has been implemented.
'''
@app.route("/", methods=["GET"])
def home():
    return render_template("main.html")

# ----- START SERVER ----- #
'''
    Initializes settings and daily stock data, starts the background scheduler,
    and launches the Flask server when this file is executed directly.
'''
if __name__ == "__main__":

    print("=" * 45)
    print("GBM Settings Server Started")
    print("=" * 45)

    print(f"Listening on port {PORT}")
    print("Server time:", datetime.now().astimezone())

    # initialize settings
    load_settings()

    # generate today's stock data if necessary
    ensure_daily_stocks()

    # start background midnight scheduler
    scheduler_thread = threading.Thread(
        target=run_scheduler,
        # allow the background thread to exit when the server process exits
        daemon=True,
        name="GBM-Scheduler"
    )

    scheduler_thread.start()

    print("[Server] Ready for connections")

    app.run(
        host=HOST,
        port=PORT,
        debug=False,
        # allow multiple HTTP requests to be handled concurrently
        threaded=True,
        # prevent the development reloader from starting a second scheduler
        use_reloader=False
    )
