//fast forward functionality

let portfolioBalance = 0; //To be updated by admin
let initialBalance = 0; //starting balance set by admin
let cashBalance = 0; //current available player balance
let internalClock = 0; //handle fastforwarding + game ending (once internal clock reaches 48, since each month is simplified to 4 weeks)
let stock1 = 0; //to be updated by data Manager
let stock2 = 0;
let stock3 = 0;

let TOTAL_WEEKS = 0;

let gameReady = false;
let gameEnded = false;


function updatePrice(stock, internalClock) { //update stock price from data manager

    if (stock === 1) {
        stock1 = dataManager.getStockPrice(1, internalClock); //get stock price from data manager based on current week
        document.getElementById('stock-price-1').textContent = '$' + stock1.toFixed(2); //update stock price in UI
    }

    if (stock === 2) {
        stock2 = dataManager.getStockPrice(2, internalClock);
        document.getElementById('stock-price-2').textContent = '$' + stock2.toFixed(2);
    }

    if (stock === 3) {
        stock3 = dataManager.getStockPrice(3, internalClock);
        document.getElementById('stock-price-3').textContent = '$' + stock3.toFixed(2);
    }
}


function updatePortfolio() { //update portfolio balance on current prices + owned stocks whenever user fast forwards

    const stock1Owned = parseInt(document.getElementById('stock-owned-1').textContent) || 0;
    const stock2Owned = parseInt(document.getElementById('stock-owned-2').textContent) || 0;
    const stock3Owned = parseInt(document.getElementById('stock-owned-3').textContent) || 0;

    const portfolio1Value = stock1 * stock1Owned; //calculate value of owned stock based on current price
    const portfolio2Value = stock2 * stock2Owned;
    const portfolio3Value = stock3 * stock3Owned;

    portfolioBalance = portfolio1Value + portfolio2Value + portfolio3Value;

    document.getElementById('owned-stock-value-1').textContent = '$' + portfolio1Value.toFixed(2); //update UI with updated values
    document.getElementById('owned-stock-value-2').textContent = '$' + portfolio2Value.toFixed(2);
    document.getElementById('owned-stock-value-3').textContent = '$' + portfolio3Value.toFixed(2);
}

//update the player's available balance in the UI
function updateBalance() {

    document.getElementById('balance-amount').textContent =
        cashBalance.toLocaleString('en-US', {
            style: 'currency',
            currency: 'USD'
        });
}


function updateDisplay() { //update stock prices, portfolio, graph, and current week

    updatePrice(1, internalClock);
    updatePrice(2, internalClock);
    updatePrice(3, internalClock);

    updatePortfolio();

    //reveal more of the graph based on the current week
    stockGraph.update(internalClock);

    //update the current week displayed to the player
    document.getElementById('game-week').textContent =
        `Week ${internalClock} / ${TOTAL_WEEKS}`;
}


function fastForward(timePeriod) { //fast forward the game by a week month or year based on updated time

    //prevent fast forwarding before the game is ready or after the game has ended
    if (!gameReady || gameEnded) {
        return;
    }

    if (timePeriod === 'week') { //if btn is week
        internalClock += 1; //increment by 1
    }

    if (timePeriod === 'month') { //if btn is month
        internalClock += 4; //increment by 4 weeks (simplify each month as 4 weeks)
    }

    if (timePeriod === 'year') { //if btn is year
        internalClock += 52; //skip a year
    }

    if (internalClock >= TOTAL_WEEKS) { //if internal clock is at or above what settings set end game
        internalClock = TOTAL_WEEKS;

        updateDisplay();

        endGame(); //end game
    }

    else {
        updateDisplay();
    }
}


//enable or disable the player's buttons
function setButtonsEnabled(enabled) {

    document.querySelectorAll(
        '.fast-forward-button, .buy-sell-button'
    ).forEach(button => {
        button.disabled = !enabled;
    });
}


document.getElementById('fast-forward-button-1').addEventListener('click', function() {
    fastForward('week');
});

document.getElementById('fast-forward-button-2').addEventListener('click', function() {
    fastForward('month');
});

document.getElementById('fast-forward-button-3').addEventListener('click', function() {
    fastForward('year');
});


function endGame() { //runs once internal clock reaches 48 weeks

    gameEnded = true;

    //disable buttons once the game has ended
    setButtonsEnabled(false);

    console.log('Game ended');
    console.log('Final stock value:', portfolioBalance);

    //EndgameDisplay() display popup with final portfolio value and profit margin and ability to copy score to clipboard
}


//initialize the game when the player loads the website
async function initializeGame() {

    //disable buttons until the stock data has been loaded
    setButtonsEnabled(false);

    try {
        //retrieve stock data from the server
        await dataManager.loadStocks();

        //set the game duration based on the timeframe
        TOTAL_WEEKS = dataManager.totalWeeks;

        //retrieve the starting balance set by the admin
        initialBalance = dataManager.getInitialBalance();

        //set the player's available balance
        cashBalance = initialBalance;

        //update the balance displayed to the player
        updateBalance();

        //initialize the graph
        stockGraph.initialize();

        //display the starting stock prices and graph
        updateDisplay();

        //allow the player to interact with the game
        gameReady = true;

        setButtonsEnabled(true);

    } catch (error) {
        console.error(error);
        document.getElementById('game-week').textContent =
            'Unable to load stock data';

        setButtonsEnabled(false);
    }
}

//start the game
initializeGame();
