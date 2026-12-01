// Leaderboard - gets/submits scores from /api/leaderboard

class Leaderboard {

    // Retrieve today's leaderboard from the server
    async load() {

        try {
            const response = await fetch("/api/leaderboard", {
                cache: "no-store"
            });

            const result = await response.json();

            if (!response.ok || !result.success) {
                throw new Error(result.message || "Unable to load leaderboard");
            }

            this.render(result.scores);

        } catch (error) {
            console.error(error);
            document.getElementById("leaderboard-list").innerHTML =
                '<li class="leaderboard-empty">Leaderboard unavailable</li>';
        }
    }

    // Submit the player's score, returns their rank
    async submit(name, score) {

        const response = await fetch("/api/leaderboard", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: name, score: score })
        });

        const result = await response.json();

        if (!response.ok || !result.success) {
            throw new Error(result.message || "Unable to submit score");
        }

        this.render(result.scores, name);

        return result.rank;
    }

    // Format money
    formatMoney(value) {
        return value.toLocaleString("en-US", {
            style: "currency",
            currency: "USD"
        });
    }

    // Display the scores (highlight player)
    render(scores, playerName = null) {

        const list = document.getElementById("leaderboard-list");
        list.innerHTML = "";

        if (scores.length === 0) {
            list.innerHTML =
                '<li class="leaderboard-empty">No scores yet today. Be the first!</li>';
            return;
        }

        scores.forEach((entry, index) => {

            const item = document.createElement("li");

            if (playerName && entry.name.toLowerCase() === playerName.toLowerCase()) {
                item.classList.add("leaderboard-me");
            }

            const rank = document.createElement("span");
            rank.className = "leaderboard-rank";
            rank.textContent = `${index + 1}.`;

            // textContent so people cant put html in their name
            const name = document.createElement("span");
            name.className = "leaderboard-name";
            name.textContent = entry.name;

            // score with P/L under it
            const result = document.createElement("span");
            result.className = "leaderboard-result";

            const score = document.createElement("span");
            score.className = "leaderboard-score";
            score.textContent = this.formatMoney(entry.score);

            const isLoss = entry.profit < 0;
            const sign = isLoss ? "-" : "+";

            const profit = document.createElement("span");
            profit.className = "leaderboard-profit";
            profit.textContent =
                `${sign}${this.formatMoney(Math.abs(entry.profit))} ` +
                `(${sign}${Math.abs(entry.profit_percent).toFixed(2)}%)`;

            // red if loss
            if (isLoss) {
                item.classList.add("leaderboard-loss");
            }

            result.append(score, profit);
            item.append(rank, name, result);
            list.appendChild(item);
        });
    }

}

const leaderboard = new Leaderboard();
