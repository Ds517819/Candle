import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import requests
import numpy as np

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ----- CLIENT CONFIGURATION ----- #
'''
    Defines the default server address, request timeout, fixed number of
    simulations, and graph colors.
'''
DEFAULT_HOST = "199.17.161.91"
DEFAULT_PORT = "5000"

NUM_SIMULATIONS = 3

REQUEST_TIMEOUT = 10

COLORS = ["green", "blue", "orange"]


# ----- CANDLES SETTINGS UI ----- #
'''
    Contains the Data Manager interface and the functions used to communicate
    with the server and display stock graphs.
'''
class CandlesManagementUI:

    # ----- INITIALIZE INTERFACE ----- #
    '''
        Builds the main window, initializes state, and creates all controls.
    '''
    def __init__(self, root):

        # store the main window and configure its title, size, and resizing behavior.
        self.root = root

        self.root.title("Candles Management Menu")
        self.root.geometry("550x810")
        self.root.resizable(False, False)

        # store input widgets by their settings keys for loading and saving.
        self.entries = {}
        self.action_buttons = []
        self.connected = False

        # track the open graph window so only one can exist at a time.
        self.preview_window = None

        # run the same cleanup function when the window close button is clicked.
        self.root.protocol( "WM_DELETE_WINDOW", self.exit_application )

        # Tkinter variables keep the connection inputs linked to their current text.
        self.host = tk.StringVar(value=DEFAULT_HOST)
        self.port = tk.StringVar(value=DEFAULT_PORT)
        self.token = tk.StringVar()

        # store the status message displayed at the bottom of the UI.
        self.status = tk.StringVar(
            value="Not connected"
        )

        # (Title) label at the top of the window
        ttk.Label(
            self.root,
            text="Candles Management Menu",
            font=("Arial", 18, "bold")
        ).pack(pady=15)

        # ----- SERVER CONNECTION ----- #
        '''
            creates the server address, port, and masked API
            token inputs, along with the connection button.
        '''
        connection_frame = ttk.LabelFrame(
            self.root,
            text="Server Connection",
            padding=15
        )

        connection_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        # allow the input column to expand across the available frame width.
        connection_frame.columnconfigure(1, weight=1)

        ttk.Label(
            connection_frame,
            text="Server IP Address:"
        ).grid(row=0, column=0, sticky="w", pady=5)

        ttk.Entry(
            connection_frame,
            textvariable=self.host
        ).grid(row=0, column=1, sticky="ew", padx=10)

        ttk.Label(
            connection_frame,
            text="Server Port:"
        ).grid(row=1, column=0, sticky="w", pady=5)

        ttk.Entry(
            connection_frame,
            textvariable=self.port
        ).grid(row=1, column=1, sticky="ew", padx=10)

        ttk.Label(
            connection_frame,
            text="API Token:"
        ).grid(row=2, column=0, sticky="w", pady=5)

        ttk.Entry(
            connection_frame,
            textvariable=self.token,
            show="*"
        ).grid(row=2, column=1, sticky="ew", padx=10)

        # create a frame to position the connect and exit buttons side by side
        connection_buttons = ttk.Frame(connection_frame)

        connection_buttons.grid(
            row=3,
            column=0,
            columnspan=2,
            pady=10
        )

        ttk.Button(
            connection_buttons,
            text="Connect",
            command=self.connect
        ).pack(side="left", padx=5)

        ttk.Button(
            connection_buttons,
            text="Exit",
            command=self.exit_application
        ).pack(side="left", padx=5)
        # ----- CANDLES SETTINGS ----- #
        '''
            Creates editable input fields for the five candles settings and stores
            references to them for later use.
        '''
        settings_frame = ttk.LabelFrame(
            self.root,
            text="Candles Settings",
            padding=15
        )

        settings_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        settings_frame.columnconfigure(1, weight=1)

        # each tuple contains the settings key, displayed label, and default value.
        fields = [
            ("time_steps", "Time Steps:", ""),
            ("time_frame", "Time Frame:", ""),
            ("initial_price", "Initial Price:", ""),
            ("initial_balance", "Initial Balance:", ""),
            ("drift", "Drift:", ""),
            ("volatility", "Volatility:", "")
        ]

        # build one label and entry widget per setting.
        for row, (key, label, default) in enumerate(fields):
            ttk.Label(
                settings_frame,
                text=label
            ).grid(
                row=row,
                column=0,
                sticky="w",
                pady=5
            )

            entry = ttk.Entry(settings_frame)

            entry.grid(
                row=row,
                column=1,
                sticky="ew",
                padx=10,
                pady=5
            )

            entry.insert(0, default)

            # keep a reference to this widget using the matching server settings key.
            self.entries[key] = entry

        # ----- BUTTONS ----- #
        '''
            Creates the main application buttons and connects each button to its
            corresponding function.
        '''
        button_frame = ttk.Frame(self.root)

        button_frame.pack(
            fill="x",
            padx=20,
            pady=10
        )

        # give both button columns equal expansion weight.
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)

        button = ttk.Button(
            button_frame,
            text="Load Settings",
            command=self.load_settings
        )
        button.grid(
            row=0,
            column=0,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="Save Settings",
            command=self.save_settings
        )
        button.grid(
            row=0,
            column=1,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="Generate Preview",
            command=self.generate_preview
        )
        button.grid(
            row=1,
            column=0,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="View Current Graph",
            command=self.view_current_graph
        )
        button.grid(
            row=1,
            column=1,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="Download Terminal Log",
            command=lambda: self.download_server_data("terminal", "Server.log")
        )
        button.grid(
            row=2,
            column=0,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="Download Daily Settings",
            command=lambda: self.download_server_data("settings", "DailySettings.txt")
        )
        button.grid(
            row=2,
            column=1,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        button = ttk.Button(
            button_frame,
            text="Download Leaderboard",
            command=lambda: self.download_server_data("leaderboard", "Leaderboard.txt")
        )
        button.grid(
            row=3,
            column=0,
            columnspan=2,
            padx=5,
            pady=5,
            sticky="ew"
        )
        self.action_buttons.append(button)

        # select the archive date used by all three download buttons
        archive_frame = ttk.Frame(button_frame)
        archive_frame.grid(row=4, column=0, columnspan=2, sticky="ew", padx=5, pady=5)
        archive_frame.columnconfigure(1, weight=1)
        ttk.Label(archive_frame, text="Download Date:").grid(row=0, column=0, sticky="w")
        self.archive_date = tk.StringVar(value="Today")
        self.archive_selector = ttk.Combobox(
            archive_frame,
            textvariable=self.archive_date,
            values=["Today"],
            state="disabled",
            postcommand=self.load_archive_dates
        )
        self.archive_selector.grid(row=0, column=1, sticky="ew", padx=10)

        # ----- STATUS BAR ----- #
        '''
            Displays messages about connections, saved settings, and graph
            operations.
        '''
        ttk.Separator(
            self.root,
            orient="horizontal"
        ).pack(fill="x", padx=20, pady=5)

        ttk.Label(
            self.root,
            textvariable=self.status,
            wraplength=500
        ).pack(pady=5)

        self.set_connected(False)
        for variable in (self.host, self.port, self.token):
            variable.trace_add("write", self.connection_changed)


    # ----- CONNECTION STATE ----- #
    '''
        Enables protected controls only after successful authentication.
        Clears settings and closes graphs when the connection is reset.
    '''
    def set_connected(self, connected):
        self.connected = connected
        self.archive_selector.configure(state="readonly" if connected else "disabled")
        if not connected:
            self.archive_date.set("Today")
            self.archive_selector.configure(values=["Today"])
        for button in self.action_buttons:
            button.configure(state="normal" if connected else "disabled")

        for entry in self.entries.values():
            entry.configure(state="normal")
            if not connected:
                entry.delete(0, tk.END)
                entry.configure(state="disabled")

        if not connected:
            self.close_preview()

    def connection_changed(self, *args):
        self.set_connected(False)
        self.status.set("Not connected")

    def require_connection(self):
        if not self.connected:
            messagebox.showerror("Connection Error", "Connect with a valid API token first.")
            return False
        try:
            response = requests.get(
                self.get_url() + "/api/settings",
                headers=self.get_headers(),
                timeout=REQUEST_TIMEOUT
            )
            response.raise_for_status()
            if not response.json().get("success"):
                raise ValueError("Authentication failed")
        except (requests.RequestException, ValueError, TypeError, AttributeError) as error:
            self.set_connected(False)
            self.status.set("Not connected")
            messagebox.showerror("Connection Error", str(error))
            return False
        return True


    # ----- GET SERVER URL ----- #
    '''
        Reads the host and port from the interface, validates them, and
        constructs the HTTP server URL.
    '''
    def get_url(self):

        # read connection values and remove surrounding whitespace.
        host = self.host.get().strip()
        port = self.port.get().strip()

        if not host:
            raise ValueError( "Enter a server IP address" )

        # reject nonnumeric ports and values outside the valid TCP port range.
        if not port.isdigit() or not 1 <= int(port) <= 65535:
            raise ValueError( "Invalid server port" )

        return f"http://{host}:{port}"


    # ----- AUTHENTICATION HEADERS ----- #
    '''
        Creates the Authorization header containing the administrator API token
        for protected requests.
    '''
    def get_headers(self):
        return { "Authorization": f"Bearer {self.token.get().strip()}" }


    # ----- CONNECT TO SERVER ----- #
    '''
        Attempts to connect by requesting the saved settings from the server.
    '''
    def connect(self):
        self.set_connected(False)
        self.status.set("Connecting to server...")
        self.load_settings(connecting=True)


    # ----- LOAD SETTINGS ----- #
    '''
        Requests saved settings from the server and updates the input fields.
        Displays an error if the request fails.
    '''
    def load_settings(self, connecting=False):
        if not connecting and not self.require_connection():
            return

        if not self.token.get().strip():
            self.set_connected(False)
            self.status.set("Not connected")
            messagebox.showerror("Connection Error", "Enter an API token.")
            return

        try:
            response = requests.get(
                self.get_url() + "/api/settings",
                headers=self.get_headers(),
                timeout=REQUEST_TIMEOUT
            )

            # raise an exception for HTTP error responses before processing the data.
            response.raise_for_status()

            # decode the JSON response into Python objects.
            result = response.json()

            if not result.get("success"):
                raise ValueError(
                    result.get("message", "Unable to load settings")
                )

            settings = result["settings"]
            self.set_connected(True)

            # update the input fields
            for field, entry in self.entries.items():
                entry.delete(0, tk.END)
                entry.insert(0, str(settings[field]))

            self.status.set( "Connected - Settings loaded successfully" )

        except ( requests.RequestException, ValueError, KeyError, TypeError, OverflowError ) as error:
            self.set_connected(False)
            self.status.set("Unable to load settings")
            messagebox.showerror(
                "Connection Error",
                str(error)
            )


    # ----- GET UPDATED SETTINGS ----- #
    '''
        Reads the current input fields, converts them to numeric values,
        enforces three simulations, and validates the resulting dictionary.
    '''
    def get_updated_settings(self):

        settings = {
            "simulations": NUM_SIMULATIONS,
            "time_steps": int(
                self.entries["time_steps"].get()
            ),
            "time_frame": float(
                self.entries["time_frame"].get()
            ),
            "initial_price": float(
                self.entries["initial_price"].get()
            ),
            "initial_balance": float(
                self.entries["initial_balance"].get()
            ),
            "drift": float(
                self.entries["drift"].get()
            ),
            "volatility": float(
                self.entries["volatility"].get()
            )
        }

        # reject invalid settings before returning them to the whomever
        self.validate_settings(settings)

        return settings


    # ----- VALIDATE SETTINGS ----- #
    '''
        Checks that the time steps and decimal settings are within the permitted
        ranges and that decimal values are finite.
    '''
    def validate_settings(self, settings):

        # map each decimal setting to its inclusive minimum and maximum.
        decimal_fields = {
            "time_frame": (0.1, 10000.0),
            "initial_price": (0.000001, 1000000000),
            "initial_balance": (0.0, 1000000000),
            "drift": (-1.0, 1.0),
            "volatility": (0.0, 5.0)
        }

        if not 1 <= settings["time_steps"] <= 10000:
            raise ValueError( "Time steps must be between 1 and 10000" )

        for field, limits in decimal_fields.items():
            value = settings[field]
            
            # reject NaN and positive or negative infinity.
            if not np.isfinite(value):
                raise ValueError( f"{field} must be finite" )

            if not limits[0] <= value <= limits[1]:
                raise ValueError(
                    f"{field} must be between "
                    f"{limits[0]} and {limits[1]}"
                )


    # ----- SAVE SETTINGS ----- #
    '''
        Sends validated settings to the server using a PUT request. Saved
        settings are intended for the next daily generation.
    '''
    def save_settings(self):
        if not self.require_connection():
            return
        
        try:
            settings = self.get_updated_settings()

            response = requests.put(
                self.get_url() + "/api/settings",
                headers=self.get_headers(),
                json=settings,
                timeout=REQUEST_TIMEOUT
            )

            # decode the JSON response into Python objects.
            result = response.json()

            if response.status_code in (401, 403):
                self.set_connected(False)

            if not response.ok or not result.get("success"):
                # use detailed validation messages returned by the server
                errors = result.get("errors")

                if errors:
                    raise ValueError( "\n".join(errors) )
                raise ValueError(
                    result.get( "message", "Unable to save settings" )
                )

            self.status.set( "Settings saved - Apply at next midnight" )

            messagebox.showinfo(
                "Settings Saved",
                "Settings saved successfully.\n\n"
                "The new settings will be used during "
                "the next midnight generation."
            )

        except ( requests.RequestException, ValueError, KeyError, TypeError, OverflowError ) as error:
            self.status.set("Unable to save settings")
            messagebox.showerror( "Settings Error", str(error) )


    # ----- LOAD ARCHIVE DATES ----- #
    '''
        Retrieves the available archive dates whenever the date selector opens.
    '''
    def load_archive_dates(self):
        if not self.connected:
            return
        try:
            response = requests.get(
                self.get_url() + "/api/download/dates",
                headers=self.get_headers(),
                timeout=REQUEST_TIMEOUT
            )
            if response.status_code in (401, 403):
                self.set_connected(False)
            response.raise_for_status()
            dates = ["Today"] + response.json()["dates"]
            self.archive_selector.configure(values=dates)
            if self.archive_date.get() not in dates:
                self.archive_date.set("Today")
        except (requests.RequestException, ValueError, KeyError, TypeError) as error:
            self.status.set("Unable to load archive dates")
            messagebox.showerror("Archive Error", str(error))


    # ----- DOWNLOAD SERVER DATA ----- #
    '''
        Downloads the selected server file after authentication and allows
        the administrator to choose where to save it locally.
    '''
    def download_server_data(self, data_type, filename):
        if not self.require_connection():
            return

        # ask where to save the downloaded file
        day = self.archive_date.get()
        if day != "Today":
            filename = day + "_" + filename
        extension = ".log" if data_type == "terminal" else ".txt"
        path = filedialog.asksaveasfilename(
            parent=self.root,
            initialfile=filename,
            defaultextension=extension,
            filetypes=[("Log files", "*.log")] if data_type == "terminal" else [("Text files", "*.txt"), ("Log files", "*.log")]
        )

        if not path:
            return

        try:
            response = requests.get(
                self.get_url() + "/api/download/" + data_type,
                params={"date": "today" if day == "Today" else day},
                headers=self.get_headers(),
                timeout=REQUEST_TIMEOUT
            )

            if response.status_code in (401, 403):
                self.set_connected(False)

            response.raise_for_status()

            # only write a successful file download to the selected location
            if "attachment" not in response.headers.get("Content-Disposition", ""):
                raise ValueError("Server did not return a downloadable file")

            with open(path, "wb") as file:
                file.write(response.content)

            self.status.set("Download saved successfully")
            messagebox.showinfo("Download Complete", f"File saved to:\n{path}")

        except (requests.RequestException, OSError, ValueError) as error:
            self.status.set("Unable to download server data")
            messagebox.showerror("Download Error", str(error))


    # ----- CLOSE EXISTING GRAPH ----- #
    '''
        Destroys the current graph window if it exists and clears its stored
        reference.
    '''
    def close_preview(self):

        if self.preview_window is not None:
            if self.preview_window.winfo_exists():
                self.preview_window.destroy()
            # track the open graph window so only one can exist at a time.
            self.preview_window = None


    # ----- GENERATE STOCK ARRAYS ----- #
    '''
        Generates three simulated stock price arrays using Geometric Brownian
        Motion and returns them with the time array.
    '''
    def generate_stocks(self, settings):

        time_steps = settings["time_steps"]
        time_frame = settings["time_frame"]
        initial_price = settings["initial_price"]
        
        drift = settings["drift"]
        volatility = settings["volatility"]

        # calculate the simulated duration of one price update.
        dt = time_frame / time_steps

        # create time array
        time_array = np.linspace( 0, time_frame, time_steps + 1 )
        
        # create three stock arrays
        prices = np.zeros((NUM_SIMULATIONS, time_steps + 1))

        # set the first column for all three stocks to the same starting price.
        prices[:, 0] = initial_price

   
        # generate random values for each stock and time step.
        random_values = np.random.normal(0, 1, (NUM_SIMULATIONS, time_steps) )

        # raise exceptions for numerical overflow and invalid NumPy operations.
        with np.errstate( over="raise", invalid="raise" ):

            # calculate each next price from the previous price for all three stocks.
            for step in range(time_steps):
                # select all stock rows and store the next prices in the next column.
                prices[:, step + 1] = (
                    prices[:, step]
                    * np.exp(
                        (drift - 0.5 * volatility ** 2) * dt    # deterministic log based price growth, including the GBM volatility correction
                        + volatility * np.sqrt(dt)      # random movement scaled by volatility and the square root of the time step.
                        * random_values[:, step]        # use the random value for each stock at this time step.
                    )
                )

        # validate generated prices
        if not np.all(np.isfinite(prices)):
            raise ValueError( "Generated stock prices are invalid" )

        # reject zero or negative prices, including numerical underflow to zero.
        if np.any(prices <= 0):
            raise ValueError( "Generated stock prices must be positive" )
            
        return time_array, prices


    # ----- GENERATE PREVIEW ----- #
    '''
        Generates a local graph using the current input values without saving
        settings or changing server data.
    '''
    def generate_preview(self):
        if not self.require_connection():
            return

        # close any existing graph
        self.close_preview()
        
        try:
            settings = self.get_updated_settings()
            
            # generate using current UI settings
            time_array, prices = self.generate_stocks(
                settings
            )

            # display generated data
            self.display_graph(
                time_array=time_array,
                prices=prices,
                title="GBM Settings Preview",
                description=( "Preview only - Server data has not changed" ),
                is_preview=True
            )

            self.status.set( "Preview generated successfully" )

        except ( ValueError, OverflowError, FloatingPointError ) as error:
            self.status.set( "Unable to generate preview" )
            messagebox.showerror( "Preview Error", str(error) )


    # ----- VIEW CURRENT SERVER GRAPH ----- #
    '''
        Requests the current daily stock arrays from the server, validates their
        dimensions and values, and displays them.
    '''
    def view_current_graph(self):
        if not self.require_connection():
            return

        # close any existing graph
        self.close_preview()

        try:
            self.status.set(
                "Requesting current stock data..."
            )

            response = requests.get(
                self.get_url() + "/api/stocks",
                timeout=REQUEST_TIMEOUT
            )

            # raise an exception for HTTP error responses before processing the data.
            response.raise_for_status()

            # decode the JSON response into Python objects.
            result = response.json()

            if not result.get("success"):
                raise ValueError(
                    result.get( "message", "Unable to retrieve stock data" )
                )

            stock_data = result["data"]

            # convert JSON lists into NumPy arrays
            time_array = np.array(
                stock_data["time"],
                dtype=float
            )

            prices = np.array(
                stock_data["prices"],
                dtype=float
            )

            market_date = stock_data["date"]
            generated_at = stock_data["generated_at"]

            # validate received data require a one dimensional time array with at least two points.
            if time_array.ndim != 1 or len(time_array) < 2:
                raise ValueError("Invalid time array")

            # require three stock rows with one price per time point.
            if prices.shape != (
                NUM_SIMULATIONS,
                len(time_array)
            ):
                raise ValueError( "Invalid stock array shape" )

            if not np.all(np.isfinite(time_array)):
                raise ValueError("Invalid time values")

            if not np.all(np.isfinite(prices)):
                raise ValueError("Invalid stock prices")

            # display server data
            self.display_graph(
                time_array=time_array,
                prices=prices,
                title=f"Current Stock Market - {market_date}",
                description=( f"Server data generated at: {generated_at}" ),
                is_preview=False
            )

            self.status.set( "Current stock data loaded successfully" )

        except ( requests.RequestException, ValueError, KeyError, TypeError, OverflowError ) as error:
            self.status.set( "Unable to load current stock data" )

            messagebox.showerror( "Stock Data Error", str(error) )

    # ----- DISPLAY GRAPH ----- #
    '''
        Creates a shared graph window for either a preview or current server
        data, plotting all three stocks together.
    '''
    def display_graph(
        self,
        time_array,
        prices,
        title,
        description,
        is_preview=False
    ):

        # ensure only one graph window exists
        self.close_preview()

        # create graph window
        self.preview_window = tk.Toplevel(self.root)

        self.preview_window.title(title)
        self.preview_window.geometry("1000x650")

        self.preview_window.protocol(
            "WM_DELETE_WINDOW",
            self.close_preview
        )

        # create Matplotlib figure
        figure = Figure(
            figsize=(10, 5),
            dpi=100
        )

        # create a single plotting area in a one-row, one-column figure.
        ax = figure.add_subplot(111)

        # plot all three stocks
        for i in range(NUM_SIMULATIONS):
            ax.plot(
                time_array,
                prices[i],
                color=COLORS[i],
                linewidth=1.5,
                label=f"Stock {i + 1}"
            )

        ax.set_title(title)
        ax.set_xlabel("Time (Years)")
        ax.set_ylabel("Stock Price ($)")

        ax.grid(True, alpha=0.3)

        ax.legend(loc="upper left")

        # adjust spacing to reduce overlap between labels and the plot.
        figure.tight_layout()

        # ----- GRAPH CONTROLS ----- #
        '''
            Creates the graph description and buttons appropriate to the current
            graph type.
        '''
        controls = ttk.Frame(self.preview_window)

        controls.pack(
            side="bottom",
            fill="x",
            pady=10
        )

        ttk.Label(
            controls,
            text=description,
            foreground="blue" if is_preview else "green"
        ).pack(pady=5)

        buttons = ttk.Frame(controls)
        buttons.pack(pady=5)

        # choose regeneration for local previews or refresh for server data.
        if is_preview:
            ttk.Button(
                buttons,
                text="Regenerate Preview",
                command=self.generate_preview
            ).pack(side="left", padx=5)

        else:
            ttk.Button(
                buttons,
                text="Refresh Current Graph",
                command=self.view_current_graph
            ).pack(side="left", padx=5)

        ttk.Button(
            buttons,
            text="Close Graph",
            command=self.close_preview
        ).pack(side="left", padx=5)

        # ----- EMBED GRAPH ----- #
        '''
            Embeds the Matplotlib figure in the Tkinter window and allows it to
            expand with the window.
        '''
        canvas = FigureCanvasTkAgg(
            figure,
            master=self.preview_window
        )

        # render the Matplotlib figure onto the Tkinter canvas.
        canvas.draw()
        
        canvas.get_tk_widget().pack(
            fill="both",
            expand=True
        )


    # ----- EXIT APPLICATION ----- #
    '''
        Closes the graph window and main client window without stopping the
        server.
    '''
    def exit_application(self):
        self.close_preview()
        self.root.destroy()


# ----- START CLIENT ----- #
'''
    Creates the main Tkinter window and starts its event loop when this file is
    run directly.
'''

if __name__ == "__main__":
    root = tk.Tk()
    app = CandlesManagementUI(root)
    # process GUI events until the main window is closed.
    root.mainloop()
    