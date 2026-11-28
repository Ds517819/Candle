import numpy as np

NUM_SIMULATIONS = 3


# ----- GENERATE STOCK DATA ----- #
'''
    this is the function that generates the stock data 
    using Geometric Brownian Motion formula. 
    It takes in a settings dictionary and returns 
    a time array and a 2D array of stock prices for 
    each simulation.
'''
def generate_stocks(settings):

    # extract data from settings
    time_steps = settings["time_steps"]
    time_frame = settings["time_frame"]
    initial_price = settings["initial_price"]
    drift = settings["drift"]
    volatility = settings["volatility"]

    dt = time_frame / time_steps

    # create time array
    time_array = np.linspace(
        0, time_frame, time_steps + 1
    )

    # create stock price array
    prices = np.zeros(
        (NUM_SIMULATIONS, time_steps + 1)
    )

    # set initial price for all three stocks
    prices[:, 0] = initial_price

    # generate random values
    random_values = np.random.normal(
        0, 1, (NUM_SIMULATIONS, time_steps)
    )

    # generate all stock prices, using np.errstate to raise exceptions on overflow or invalid operations
    with np.errstate(over="raise", invalid="raise"):
        # generate stock prices using Geometric Brownian Motion formula
        for step in range(time_steps):                      # loop through each time step
            prices[:, step + 1] = (                         # stores the next stock prices
                prices[:, step]                             # retrieves the current price of all three stocks.
                * np.exp(                                   # apply exponential growth
                    (drift - 0.5 * volatility ** 2) * dt    # calculate the deterministic growth (no randomness)
                    + volatility * np.sqrt(dt)              # calculate the stochastic growth (randomness)
                    * random_values[:, step]                # apply the random values to each stock's growth
                )
            )

    # validate generated prices
    if not np.all(np.isfinite(prices)):
        raise ValueError("Generated stock prices are invalid")

    if np.any(prices <= 0):
        raise ValueError("Stock prices must be positive")

    # return the time array and stock prices for the 3 simulations
    return time_array, prices
