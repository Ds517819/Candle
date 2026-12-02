class StockGraph {

    constructor() {
        this.chart = null;
        this.colors = ["green", "blue", "orange"];
    }

    // Initialize the player's graph
    initialize() {

        const canvas = document.getElementById("graph");

        const datasets = [];
        
        const names = dataManager.getStockNames(); 

        for (let i = 0; i < 3; i++) {

            datasets.push({
                label: names[i],
                data: [],
                borderColor: this.colors[i],
                backgroundColor: this.colors[i],
                borderWidth: 2,
                pointRadius: 0,
                pointHoverRadius: 4,
                tension: 0,
                fill: false
            });
        }

        this.chart = new Chart(canvas, {

            type: "line",

            data: {
                datasets: datasets
            },

            options: {

                responsive: true,
                maintainAspectRatio: false,

                animation: false,

                interaction: {
                    mode: "index",
                    intersect: false
                },

                plugins: {
                    legend: {
                        display: true,
                        position: "top"
                    }
                },

                scales: {

                    x: {
                        type: "linear",
                        min: 0,
                        max: dataManager.totalWeeks,

                        ticks: {
                	    maxTicksLimit: 7,
    			    precision: 0
                        },

                        title: {
                            display: true,
                            text: "Week"
                        }
                    },

                    y: {
                        title: {
                            display: true,
                            text: "Stock Price ($)"
                        }
                    }
                }
            }
        });
    }

    // Update the graph based on current game week
    update(week) {

        const totalSteps =
            dataManager.getTotalPoints() - 1;

        for (let stock = 1; stock <= 3; stock++) {

            const history =
                dataManager.getStockHistory(stock, week);

            this.chart.data.datasets[stock - 1].data =
                history.map((price, index) => ({

                    x: (index / totalSteps)
                        * dataManager.totalWeeks,

                    y: price

                }));
        }

        this.chart.update();
    }

}

const stockGraph = new StockGraph();
