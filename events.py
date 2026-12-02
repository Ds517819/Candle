import random


# ----- NEWS EVENT SETTINGS ----- #

#Controls how news events are generated from the daily stock data.

EVENT_THRESHOLD = 0.10        # a 10% rise or drop creates a news event
EVENT_WINDOW_WEEKS = 8        # how many weeks ahead the price change is measured
EVENT_LEAD_WEEKS = 3          # news appears this many weeks BEFORE the price starts moving
MAX_EVENTS_PER_STOCK = 3      

# change this number whenever event rules change so saved events are rebuilt
EVENTS_VERSION = 1


STOCK_NAME_POOL = [
    "NOVA", "ORBX", "KITE", "ZYNC", "LUMA", "VORA",
    "PIXL", "TERA", "QUIL", "BRYX", "HALO", "MIRA",
    "ZEPH", "CRUX", "FLUX", "NEXA", "OPAL", "RIVO",
    "SOLV", "TRIX", "VEXA", "WAVE", "YOTA", "AXIS",
]

# {name} is replaced with the stock name
GOOD_NEWS = [
    "{name} crushes quarterly earnings expectations",
    "{name} agrees to be acquired at a premium",
    "{name} unveils a breakthrough product",
    "{name} wins a multi-billion dollar government contract",
    "Regulators approve {name}'s flagship product",
    "{name} raises its full-year revenue forecast",
    "{name}'s biggest rival goes bankrupt",
    "Famous billionaire investor buys a large stake in {name}",
    "{name} announces a massive stock buyback",
    "{name} wins a major patent lawsuit",
    "{name} signs a partnership with a tech giant",
    "{name} hires a star CEO",
    "{name}'s new product goes viral",
    "{name} is added to a major market index",
    "{name} expands into a huge new overseas market",
    "Short sellers scramble as {name} squeezes higher",
    "Analysts upgrade {name} to 'Strong Buy'",
    "{name}'s trial results beat all expectations",
    "New tax break boosts {name}'s industry",
    "{name} lands an exclusive licensing deal",
    "{name}'s cost cuts send profit margins soaring",
    "{name} announces a surprise special dividend",
    "{name} reports record holiday sales",
    "Major lawsuit against {name} is dismissed",
    "{name} posts its first profitable quarter ever",
]

BAD_NEWS = [
    "{name} badly misses earnings expectations",
    "{name}'s CEO resigns amid scandal",
    "{name} issues a massive product recall",
    "{name} under investigation for accounting fraud",
    "{name} suffers a data breach affecting millions",
    "Regulators reject {name}'s key product",
    "{name} cuts its full-year forecast",
    "Government sues {name} for antitrust violations",
    "{name}'s biggest customer cancels its contract",
    "Factory fire halts {name}'s production",
    "New tariffs hit {name}'s main imports",
    "Rival launches a cheaper alternative to {name}'s product",
    "Short seller publishes damaging report on {name}",
    "{name}'s trial fails to meet its goals",
    "{name} loses a major patent lawsuit",
    "{name}'s celebrity spokesperson sparks PR disaster",
    "{name} announces large layoffs",
    "{name}'s credit rating is cut to junk",
    "{name}'s merger deal collapses",
    "Supply shortage halts {name}'s deliveries",
    "{name} floods the market with new shares",
    "Customer boycott of {name} spreads nationwide",
    "{name}'s key product is banned overseas",
    "{name} suspends its dividend",
    "{name} executives caught dumping shares",
]

#  WEEK TO PRICE 

    #Converts a game week into a position in the price list.
    #same math as getIndex() so server and browser agree which price belongs to which week
   
def week_to_index(week, total_weeks, time_steps):

    # keep the week inside the game (not below 0, not past the last week)
    if week < 0:
        week = 0
    if week > total_weeks:
        week = total_weeks

    return round(week / total_weeks * time_steps)
#PICK TODAY'S STOCK NAMES 

def pick_stock_names():

    names = STOCK_NAME_POOL.copy()
    random.shuffle(names)

    return names[:3]     # the first 3 names after shuffling

#sorting

#tell Python's sort what to sort by.

# size of a price move, ignoring up or down (a -12% drop counts as 12)
def move_size(move):
    return abs(move["change"])


# the week an event is shown
def event_week(event):
    return event["week"]


# generate events

#Looks ahead through each stock's prices. When a stock rises or drops by
#EVENT_THRESHOLD or more over the next EVENT_WINDOW_WEEKS weeks, a matching
#headline is shown EVENT_LEAD_WEEKS weeks BEFORE that move starts, so players
#read the news first and can buy or sell before the price changes.
#Returns a list of events sorted by week.

def generate_events(settings, prices, names):

    time_steps = settings["time_steps"]

    # same total week calculation as DataManager.js
    total_weeks = round(settings["time_frame"] * 52)
    if total_weeks < 1:
        total_weeks = 1

    # how many weeks ahead to look (shorter for very short games)
    window = EVENT_WINDOW_WEEKS
    if window > total_weeks // 4:
        window = total_weeks // 4
    if window < 1:
        window = 1

    events = []

    # go through each of the 3 stocks
    for stock in range(len(prices)):

        name = names[stock]
        stock_prices = prices[stock]

        # every big price move found for this stock
        big_moves = []

        # scan the game week by week
        week = 0
        while week + window <= total_weeks:

            start_price = stock_prices[week_to_index(week, total_weeks, time_steps)]
            end_price = stock_prices[week_to_index(week + window, total_weeks, time_steps)]

            # percent change as a decimal (0.12 = up 12%, -0.12 = down 12%)
            change = end_price / start_price - 1

            if abs(change) >= EVENT_THRESHOLD:
                big_moves.append({"week": week, "change": change})
                week = week + window    # skip past this move so events do not overlap
            else:
                week = week + 1

        # keep only the biggest moves for this stock
        big_moves.sort(key=move_size, reverse=True)
        big_moves = big_moves[:MAX_EVENTS_PER_STOCK]

        # shuffled copies of the headlines so each stock gets different ones
        good_headlines = GOOD_NEWS.copy()
        bad_headlines = BAD_NEWS.copy()
        random.shuffle(good_headlines)
        random.shuffle(bad_headlines)

        for move in big_moves:

            # good news for a rise, bad news for a drop
            if move["change"] > 0:
                headline = good_headlines.pop()
            else:
                headline = bad_headlines.pop()

            # show the news before the move begins (never before week 0)
            news_week = move["week"] - EVENT_LEAD_WEEKS
            if news_week < 0:
                news_week = 0

            events.append({
                "week": news_week,
                "move_week": move["week"],
                "stock": stock + 1,
                "stock_name": name,
                "headline": headline.format(name=name)
            })

    # put all events in order from first to last week
    events.sort(key=event_week)

    return events
