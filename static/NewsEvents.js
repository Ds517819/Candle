// news events

class NewsFeed {

    constructor() {
        this.maxShown = 20;         
        this.visibleHeight = 170;   
        this.lastWeek = 0;          // week shown on the previous update
    }

    // Retrieve the news events that came with today's stock data
    getEvents() {

        if (dataManager.stockData && dataManager.stockData.events) {
            return dataManager.stockData.events;
        }

        return [];   // no events yet
    }

    // Make the news list a fixed size box that scrolls
    makeScrollable(list) {
        list.style.display = "flex";
        list.style.flexDirection = "column";
        list.style.gap = "6px";
        list.style.width = "100%";
        list.style.marginTop = "6px";                    
        list.style.height = this.visibleHeight + "px";   
        list.style.overflowY = "auto";                    // scroll bar when headlines don't fit
    }

    // Show the headlines that have happened by the current week
    update(week) {

        const list = document.getElementById("news-list");
        this.makeScrollable(list);

        // remove the old headlines from the box
        list.innerHTML = "";

        // collect the events that have happened by this week
        const events = this.getEvents();
        const happened = [];

        for (let i = 0; i < events.length; i++) {
            if (events[i].week <= week) {
                happened.push(events[i]);
            }
        }

        // newest headline first
        happened.sort(function(a, b) {
            return b.week - a.week;
        });

        // nothing has happened yet
        if (happened.length === 0) {
            const empty = document.createElement("div");
            empty.className = "news-empty";
            empty.textContent = "No market news yet.";
            list.appendChild(empty);

            this.lastWeek = week;
            return;
        }

        // add each headline to the box 
        for (let i = 0; i < happened.length && i < this.maxShown; i++) {

            const event = happened[i];

            const item = document.createElement("div");
            item.className = "news-item";
            item.style.flexShrink = "0";    // keep each headline full size inside the scroll box

            // mark headlines that appeared since the last fast forward
            if (event.week > this.lastWeek || (week === 0 && event.week === 0)) {
                item.classList.add("news-new");
            }

            // headline and week on one line
            // textContent is used so headlines cannot inject HTML
            const headline = document.createElement("div");
            headline.className = "news-headline";
            headline.textContent = event.headline + " (Week " + event.week + ")";

            item.appendChild(headline);
            list.appendChild(item);
        }

        list.scrollTop = 0;     // jump back to the newest headline

        this.lastWeek = week;
    }
}

const newsFeed = new NewsFeed();
