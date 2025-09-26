import sqlite3
import json
from flask import Flask, request, jsonify, render_template_string

# Define the HTML template as a single string.
# This includes the form, the chart containers, and all CSS and JavaScript.
# Tailwind CSS is loaded via CDN for a modern, responsive design.
# Chart.js is used to render the data visualization.
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Personal Health Tracker</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700&display=swap" rel="stylesheet">
    <style>
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f3f4f6;
        }
        .container {
            max-width: 900px;
        }
    </style>
</head>
<body class="bg-gray-100 min-h-screen flex items-center justify-center p-4">
    <div class="container bg-white rounded-xl shadow-lg p-8 md:p-12 space-y-8">
        <header class="text-center">
            <h1 class="text-3xl md:text-4xl font-bold text-gray-800 mb-2">Health Tracker Dashboard</h1>
            <p class="text-gray-500">Log your daily progress and visualize your habits.</p>
        </header>

        <!-- Input Form -->
        <section class="bg-gray-50 p-6 rounded-lg shadow-inner">
            <h2 class="text-2xl font-semibold text-gray-700 mb-4">Log Your Health Data</h2>
            <form id="health-form" class="space-y-4">
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                        <label for="calories" class="block text-sm font-medium text-gray-700">Calories (kcal)</label>
                        <input type="number" id="calories" name="calories" placeholder="e.g., 2000" class="mt-1 block w-full px-3 py-2 bg-white border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm">
                    </div>
                    <div>
                        <label for="exercise" class="block text-sm font-medium text-gray-700">Exercise (min)</label>
                        <input type="number" id="exercise" name="exercise" placeholder="e.g., 60" class="mt-1 block w-full px-3 py-2 bg-white border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm">
                    </div>
                    <div>
                        <label for="water" class="block text-sm font-medium text-gray-700">Water (L)</label>
                        <input type="number" id="water" name="water" step="0.1" placeholder="e.g., 2.5" class="mt-1 block w-full px-3 py-2 bg-white border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm">
                    </div>
                </div>
                <div class="text-center">
                    <button type="submit" class="w-full md:w-auto px-6 py-2 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors">
                        Add Entry
                    </button>
                </div>
            </form>
        </section>

        <!-- Charts Section -->
        <section class="space-y-8">
            <h2 class="text-2xl font-semibold text-gray-700 text-center">Your Progress</h2>
            <div class="overflow-y-auto" style="max-height: 400px;">
                <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
                    <div class="bg-gray-50 p-6 rounded-lg shadow-inner flex flex-col items-center">
                        <h3 class="text-xl font-medium text-gray-700 mb-4">Calories</h3>
                        <canvas id="caloriesChart" style="height:250px;"></canvas>
                    </div>
                    <div class="bg-gray-50 p-6 rounded-lg shadow-inner flex flex-col items-center">
                        <h3 class="text-xl font-medium text-gray-700 mb-4">Exercise</h3>
                        <canvas id="exerciseChart" style="height:250px;"></canvas>
                    </div>
                    <div class="bg-gray-50 p-6 rounded-lg shadow-inner flex flex-col items-center">
                        <h3 class="text-xl font-medium text-gray-700 mb-4">Water Intake</h3>
                        <canvas id="waterChart" style="height:250px;"></canvas>
                    </div>
                </div>
            </div>
        </section>
    </div>

    <!-- Message Box -->
    <div id="message-box" class="fixed inset-x-0 bottom-4 flex justify-center z-50 hidden">
        <div class="bg-gray-800 text-white px-6 py-3 rounded-lg shadow-xl text-sm transition-all duration-300 transform translate-y-full opacity-0">
            Entry added successfully!
        </div>
    </div>

    <script>
        document.addEventListener('DOMContentLoaded', () => {
            const form = document.getElementById('health-form');
            const messageBox = document.getElementById('message-box');
            const messageText = messageBox.querySelector('div');
            let charts = {};

            // Function to show a temporary message box
            function showMessage(message, type = 'success') {
                messageText.textContent = message;
                messageText.className = `px-6 py-3 rounded-lg shadow-xl text-sm transition-all duration-300 transform opacity-0 ${type === 'error' ? 'bg-red-600' : 'bg-green-600'}`;
                messageBox.classList.remove('hidden');
                setTimeout(() => {
                    messageText.classList.remove('translate-y-full');
                    messageText.classList.add('translate-y-0', 'opacity-100');
                }, 10);
                setTimeout(() => {
                    messageText.classList.remove('opacity-100');
                    messageText.classList.add('opacity-0');
                    setTimeout(() => messageBox.classList.add('hidden'), 300);
                }, 3000);
            }

            // Function to fetch data and update charts
            async function fetchAndRenderCharts() {
                try {
                    const response = await fetch('/data');
                    if (!response.ok) {
                        throw new Error('Network response was not ok');
                    }
                    const data = await response.json();
                    
                    const dates = data.map(entry => {
                        const date = new Date(entry.timestamp);
                        return date.toLocaleDateString();
                    });
                    const calories = data.map(entry => entry.calories);
                    const exercise = data.map(entry => entry.exercise);
                    const water = data.map(entry => entry.water);

                    // Destroy old charts to prevent duplicate canvases
                    if (charts.calories) charts.calories.destroy();
                    if (charts.exercise) charts.exercise.destroy();
                    if (charts.water) charts.water.destroy();

                    const chartOptions = {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: { beginAtZero: true }
                        },
                        plugins: {
                            legend: { display: false }
                        }
                    };

                    // Create new charts
                    charts.calories = new Chart(document.getElementById('caloriesChart'), {
                        type: 'bar',
                        data: {
                            labels: dates,
                            datasets: [{
                                label: 'Calories',
                                data: calories,
                                backgroundColor: 'rgba(59, 130, 246, 0.6)', // blue-500
                                borderColor: 'rgba(59, 130, 246, 1)',
                                borderWidth: 1
                            }]
                        },
                        options: chartOptions
                    });

                    charts.exercise = new Chart(document.getElementById('exerciseChart'), {
                        type: 'line',
                        data: {
                            labels: dates,
                            datasets: [{
                                label: 'Exercise',
                                data: exercise,
                                backgroundColor: 'rgba(16, 185, 129, 0.6)', // emerald-500
                                borderColor: 'rgba(16, 185, 129, 1)',
                                borderWidth: 2,
                                tension: 0.4
                            }]
                        },
                        options: chartOptions
                    });

                    charts.water = new Chart(document.getElementById('waterChart'), {
                        type: 'bar',
                        data: {
                            labels: dates,
                            datasets: [{
                                label: 'Water',
                                data: water,
                                backgroundColor: 'rgba(99, 102, 241, 0.6)', // indigo-500
                                borderColor: 'rgba(99, 102, 241, 1)',
                                borderWidth: 1
                            }]
                        },
                        options: chartOptions
                    });

                } catch (error) {
                    console.error('Error fetching data:', error);
                    showMessage('Failed to load data.', 'error');
                }
            }

            // Handle form submission
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                const formData = new FormData(form);
                const data = Object.fromEntries(formData.entries());

                // Client-side validation
                if (!data.calories && !data.exercise && !data.water) {
                    showMessage('Please enter at least one value.', 'error');
                    return;
                }
                
                try {
                    const response = await fetch('/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json'
                        },
                        body: JSON.stringify(data)
                    });

                    if (response.ok) {
                        form.reset();
                        showMessage('Entry added successfully!');
                        fetchAndRenderCharts(); // Only update charts after new input
                    } else {
                        throw new Error('Submission failed');
                    }
                } catch (error) {
                    console.error('Submission Error:', error);
                    showMessage('Failed to add entry.', 'error');
                }
            });
        });
    </script>
</body>
</html>
"""

app = Flask(__name__)
DATABASE_FILE = "health.db"

# Function to get a database connection
def get_db_connection():
    conn = sqlite3.connect(DATABASE_FILE)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

# Function to initialize the database
def init_db():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS health_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                calories INTEGER,
                exercise INTEGER,
                water REAL
            )
        """)
        conn.commit()

# Initialize the database when the app starts
init_db()

# Main route for the health tracker dashboard
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Handle form submission
        data = request.json
        calories = data.get("calories")
        exercise = data.get("exercise")
        water = data.get("water")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO health_entries (calories, exercise, water) VALUES (?, ?, ?)",
                (calories, exercise, water)
            )
            conn.commit()
        
        return jsonify({"status": "success"})

    # On GET request, render the main page with embedded HTML
    return render_template_string(HTML_TEMPLATE)

# API endpoint to fetch all health data for the charts
@app.route("/data", methods=["GET"])
def get_data():
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM health_entries ORDER BY timestamp")
        entries = cursor.fetchall()
        
    # Convert the fetched rows to a list of dictionaries for JSON serialization
    data = [dict(row) for row in entries]
    return jsonify(data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
