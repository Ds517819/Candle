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

    //show the news headlines that have happened by the current week
    newsFeed.update(internalClock);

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


//buy and sell

//get how many of a stock the player owns
function getOwned(stock) {
    return parseInt(document.getElementById(`stock-owned-${stock}`).textContent) || 0;
}

//update owned amount in UI
function setOwned(stock, amount) {
    document.getElementById(`stock-owned-${stock}`).textContent = `${amount} owned`;
}

//get today's name of stock 1, 2 or 3
function getStockName(stock) {
    const names = dataManager.getStockNames();
    return names[stock - 1];
}

//put today's stock names next to the prices
function showStockNames() {
    for (let stock = 1; stock <= 3; stock++) {
        document.getElementById('stock-name-' + stock).textContent = getStockName(stock);
    }
}

//get current price of stock 1, 2 or 3
function getCurrentPrice(stock) {
    return [stock1, stock2, stock3][stock - 1];
}

//message under buy/sell buttons, red if error
function showTradeMessage(message, isError) {
    const element = document.getElementById('trade-message');
    element.textContent = message;
    element.classList.toggle('error', isError);
}

//get amounts from input boxes, null if something is invalid
function readTradeAmounts() {

    const amounts = [];

    for (let stock = 1; stock <= 3; stock++) {

        const text = document.getElementById(`stock-amount-input-${stock}`).value.trim();

        if (text === '') { //empty = 0
            amounts.push(0);
            continue;
        }

        if (!/^\d+$/.test(text)) { //whole numbers only
            showTradeMessage(`${getStockName(stock)}: enter a whole number of shares`, true);
            return null;
        }

        amounts.push(parseInt(text));
    }

    if (amounts.every(amount => amount === 0)) {
        showTradeMessage('Enter how many shares in the box next to a stock', true);
        return null;
    }

    return amounts;
}

//clear inputs after buying/selling
function clearTradeInputs() {
    for (let stock = 1; stock <= 3; stock++) {
        document.getElementById(`stock-amount-input-${stock}`).value = '';
    }
}

//buy stocks at current price
function buyStocks() {

    if (!gameReady || gameEnded) {
        return;
    }

    const amounts = readTradeAmounts();
    if (amounts === null) {
        return;
    }

    let totalCost = 0;
    for (let stock = 1; stock <= 3; stock++) {
        totalCost += amounts[stock - 1] * getCurrentPrice(stock);
    }

    if (totalCost > cashBalance) {
        showTradeMessage(
            `Not enough cash: that costs ${formatMoney(totalCost)}, you have ${formatMoney(cashBalance)}`,
            true
        );
        return;
    }

    for (let stock = 1; stock <= 3; stock++) {
        setOwned(stock, getOwned(stock) + amounts[stock - 1]);
    }

    //round to cents (floating point stuff)
    cashBalance = Math.round((cashBalance - totalCost) * 100) / 100;

    updateBalance();
    updatePortfolio();
    clearTradeInputs();
    showTradeMessage(`Bought for ${formatMoney(totalCost)}`, false);
}

//sell stocks at current price
function sellStocks() {

    if (!gameReady || gameEnded) {
        return;
    }

    const amounts = readTradeAmounts();
    if (amounts === null) {
        return;
    }

    for (let stock = 1; stock <= 3; stock++) {
        if (amounts[stock - 1] > getOwned(stock)) {
            showTradeMessage(`You only own ${getOwned(stock)} ${getStockName(stock)}`, true);
            return;
        }
    }

    let totalValue = 0;
    for (let stock = 1; stock <= 3; stock++) {
        totalValue += amounts[stock - 1] * getCurrentPrice(stock);
        setOwned(stock, getOwned(stock) - amounts[stock - 1]);
    }

    cashBalance = Math.round((cashBalance + totalValue) * 100) / 100;

    updateBalance();
    updatePortfolio();
    clearTradeInputs();
    showTradeMessage(`Sold for ${formatMoney(totalValue)}`, false);
}

document.getElementById('buy-button').addEventListener('click', buyStocks);

document.getElementById('sell-button').addEventListener('click', sellStocks);


document.getElementById('fast-forward-button-1').addEventListener('click', function() {
    fastForward('week');
});

document.getElementById('fast-forward-button-2').addEventListener('click', function() {
    fastForward('month');
});

document.getElementById('fast-forward-button-3').addEventListener('click', function() {
    fastForward('year');
});


//format number as $x,xxx.xx
function formatMoney(value) {
    return value.toLocaleString('en-US', {
        style: 'currency',
        currency: 'USD'
    });
}


//final score = cash + value of owned stocks
function calculateFinalScore() {

    //make sure portfolio uses final prices
    updatePortfolio();

    const finalScore = cashBalance + portfolioBalance;
    const profit = finalScore - initialBalance;
    const profitPercent = initialBalance > 0 ? (profit / initialBalance) * 100 : 0;

    return {
        finalScore: finalScore,
        cash: cashBalance,
        stockValue: portfolioBalance,
        profit: profit,
        profitPercent: profitPercent
    };
}


//show end game popup with final score
function showEndGameScreen(result) {

    const sign = result.profit >= 0 ? '+' : '-';
    const profitText =
        `${sign}${formatMoney(Math.abs(result.profit))} ` +
        `(${sign}${Math.abs(result.profitPercent).toFixed(2)}%)`;

    document.getElementById('final-score').textContent = formatMoney(result.finalScore);

    const profitElement = document.getElementById('final-profit');
    profitElement.textContent = profitText;
    profitElement.classList.toggle('loss', result.profit < 0);

    document.getElementById('final-cash').textContent = formatMoney(result.cash);
    document.getElementById('final-stocks').textContent = formatMoney(result.stockValue);
    document.getElementById('final-start').textContent = formatMoney(initialBalance);

    document.getElementById('end-game-overlay').hidden = false;
}


//close popup so player can see the graph
document.getElementById('close-end-game').addEventListener('click', function() {
    document.getElementById('end-game-overlay').hidden = true;
});


let finalResult = null; //used by share button + leaderboard


//share score

let submittedName = null; //null until score is submitted
let submittedRank = null; //rank from server


//text that gets copied when sharing
function buildShareText(result) {

    const sign = result.profit >= 0 ? '+' : '-';
    const icon = result.profit >= 0 ? '📈' : '📉';

    const lines = [`Candle ${dataManager.stockData.date} ${icon}`];

    if (submittedName) {
        lines.push(`${submittedName}: #${submittedRank} today`);
    }

    return [
        ...lines,
        `Final score: ${formatMoney(result.finalScore)}`,
        `${sign}${formatMoney(Math.abs(result.profit))} (${sign}${Math.abs(result.profitPercent).toFixed(2)}%)`,
        `Play at ${window.location.origin}`
    ].join('\n');
}

//copy to clipboard (navigator.clipboard doesnt work on http so use execCommand as backup)
async function copyToClipboard(text) {

    if (navigator.clipboard && window.isSecureContext) {
        try {
            await navigator.clipboard.writeText(text);
            return true;
        } catch (error) {
            //try other way
        }
    }

    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();

    let copied = false;
    try {
        copied = document.execCommand('copy');
    } catch (error) {
        copied = false;
    }

    document.body.removeChild(textarea);
    return copied;
}

//save name so it autofills next time
function getSavedName() {
    try {
        return localStorage.getItem('candlePlayerName') || '';
    } catch (error) {
        return '';
    }
}

function saveName(name) {
    try {
        localStorage.setItem('candlePlayerName', name);
    } catch (error) {
        //localStorage blocked, just dont save it
    }
}

function showShareMessage(message, isError) {
    const element = document.getElementById('share-message');
    element.textContent = message;
    element.classList.toggle('error', isError);
}

//copy share text, button says Copied! for 2 sec
async function copyShareText(button) {

    const copied = await copyToClipboard(buildShareText(finalResult));

    button.textContent = copied ? 'Copied!' : 'Could not copy';

    setTimeout(function() {
        button.textContent = 'Share Score';
    }, 2000);
}

//share btn - first click asks for name, second submits + copies, after that just copies
document.getElementById('share-score').addEventListener('click', async function() {

    if (!finalResult) {
        return;
    }

    const button = this;
    const nameRow = document.getElementById('name-row');
    const nameInput = document.getElementById('player-name');

    //already submitted
    if (submittedName) {
        await copyShareText(button);
        return;
    }

    //first click show name input
    if (nameRow.hidden) {
        nameRow.hidden = false;
        nameInput.value = getSavedName();
        nameInput.focus();
        button.textContent = 'Submit & Share';
        return;
    }

    const name = nameInput.value.trim();

    if (name === '') {
        showShareMessage('Enter a name first', true);
        nameInput.focus();
        return;
    }

    button.disabled = true;
    button.textContent = 'Submitting...';

    try {
        submittedRank = await leaderboard.submit(name, finalResult.finalScore);
        submittedName = name;
        saveName(name);

        nameInput.disabled = true;
        showShareMessage(`You're #${submittedRank} today!`, false);

        await copyShareText(button);

    } catch (error) {
        showShareMessage(error.message, true);
        button.textContent = 'Submit & Share';

    } finally {
        button.disabled = false;
    }
});

//enter key submits
document.getElementById('player-name').addEventListener('keydown', function(event) {
    if (event.key === 'Enter') {
        document.getElementById('share-score').click();
    }
});


function endGame() { //runs once internal clock reaches the end

    gameEnded = true;

    //disable buttons once the game has ended
    setButtonsEnabled(false);

    finalResult = calculateFinalScore();

    console.log('Game ended');
    console.log('Final score:', finalResult.finalScore);

    showEndGameScreen(finalResult);
}


//initialize the game when the player loads the website
async function initializeGame() {

    //disable buttons until the stock data has been loaded
    setButtonsEnabled(false);

    //load leaderboard
    leaderboard.load();

    try {
        //retrieve stock data from the server
        await dataManager.loadStocks();

        //set the game duration based on the timeframe
        TOTAL_WEEKS = dataManager.totalWeeks;

        //show today's stock names
        showStockNames();
        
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
