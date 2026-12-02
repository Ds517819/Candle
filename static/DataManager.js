class DataManager {

    constructor() {
        this.stockData = null;
        this.totalWeeks = 0;
    }
    
    // Retrieve today's stock names, pl1-pl3 are just placeholders and backups until data comes in
    getStockNames() {

        if (this.stockData && this.stockData.names) {
            return this.stockData.names;
        }

        return ["PL1", "PL2", "PL3"];
    }

    // Retrieve today's stock data from the server
    async loadStocks() {

        const response = await fetch("/api/stocks", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error(
                "Unable to retrieve stock data: " + response.status
            );
        }

        const result = await response.json();

        if (!result.success) {
            throw new Error(result.message);
        }

        //make sure the server returned valid stock data
        if (!result.data || !result.data.settings) {
            throw new Error("Invalid stock data received from server");
        }

        this.stockData = result.data;

        //calculate total game weeks based on the timeframe
        this.totalWeeks = Math.max(
            1,
            Math.round(this.stockData.settings.time_frame * 52)
        );

        console.log("Stock data loaded");
        console.log("Time frame:", this.stockData.settings.time_frame);
        console.log("Total weeks:", this.totalWeeks);
    }

    // Convert game week to stock array index
    getIndex(week) {

        const totalSteps = this.stockData.time.length - 1;

        week = Math.max(0, Math.min(week, this.totalWeeks));

        return Math.round(
            (week / this.totalWeeks) * totalSteps
        );
    }

    // Retrieve the price of one stock
    getStockPrice(stock, week) {

        const index = this.getIndex(week);

        return this.stockData.prices[stock - 1][index];
    }

    // Retrieve visible historical prices
    getStockHistory(stock, week) {

        const index = this.getIndex(week);

        return this.stockData.prices[stock - 1]
            .slice(0, index + 1);
    }

    // Retrieve the total number of data points
    getTotalPoints() {
        return this.stockData.time.length;
    }
    
    // Retrieve the player's starting balance
    getInitialBalance() {
        return this.stockData.settings.initial_balance ?? 10000.0;
    }

}

const dataManager = new DataManager();
