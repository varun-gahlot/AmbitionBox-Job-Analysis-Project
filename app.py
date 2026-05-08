from flask import Flask, render_template, request
import csv
import os
import pandas as pd
import plotly.graph_objs as go

app = Flask(__name__)

# Path where all city CSV files are stored
CSV_FOLDER = r"C:\Users\HP\OneDrive\Desktop\Ambition Box\scrapped_data"

# Ensure static folder exists for saving charts if needed
STATIC_FOLDER = 'static'
os.makedirs(STATIC_FOLDER, exist_ok=True)


@app.route("/", methods=["GET"])
def index():
    """
    Renders the main dashboard page
    """
    return render_template("index.html")


@app.route("/show_table", methods=["POST"])
def show_table():
    city = request.form.get("city")
    rating = request.form.get("rating")

    if not city:
        return "Please select a city"

    # Build CSV filename
    csv_file = f"{city}.csv"
    file_path = os.path.join(CSV_FOLDER, csv_file)

    if not os.path.exists(file_path):
        return f"CSV file not found for {city}"

    data = []

    # Read CSV file
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        # Normalize headers (Name → name, Rating → rating)
        headers = [h.strip().lower() for h in reader.fieldnames]

        for row in reader:
            # Normalize row keys
            row = {k.strip().lower(): v for k, v in row.items()}

            # Filter by rating
            if rating:
                try:
                    if float(row["rating"]) < float(rating):
                        continue
                except ValueError:
                    continue

            data.append(row)

    # 🔹 Sort data by rating in descending order
    data.sort(key=lambda x: float(x.get("rating", 0)), reverse=True)

    return render_template(
        "table.html",
        headers=headers,
        data=data,
        city=city,
        rating=rating,
        total=len(data)
    )


@app.route("/show_visualization", methods=["POST"])
def show_visualization():
    """Generate interactive visualizations for the selected city and rating"""
    city = request.form.get("city")
    rating_filter = request.form.get("rating")

    if not city:
        return "Please select a city"

    csv_file = f"{city}.csv"
    file_path = os.path.join(CSV_FOLDER, csv_file)

    if not os.path.exists(file_path):
        return f"CSV file not found for {city}"

    # Load CSV into pandas
    df = pd.read_csv(file_path)

    # Normalize column names
    df.columns = [c.strip().lower() for c in df.columns]

    # Filter by rating if provided
    if rating_filter:
        try:
            df = df[df['rating'].astype(float) >= float(rating_filter)]
        except ValueError:
            pass

    if df.empty:
        return "No data available for the selected city and rating."

    # Sort descending by rating and take top 50
    df = df.sort_values(by='rating', ascending=False)
    top50 = df.head(50).to_dict(orient='records')

    # ------------------------
    # Summary statistics
    # ------------------------
    visualization_stats = {
        "total_jobs": len(df),
        "average_rating": round(df['rating'].astype(float).mean(), 2),
        "median_rating": round(df['rating'].astype(float).median(), 2),
        "industries": df['industry'].value_counts().to_dict()
    }

    # ------------------------
    # Plotly Visualizations
    # ------------------------

    pie = go.Figure(go.Pie(
        labels=list(visualization_stats['industries'].keys()),
        values=list(visualization_stats['industries'].values()),
        hole=0.3
    ))
    pie.update_layout(title=f"Jobs Distribution by Industry in {city}")

    avg_rating_per_industry = df.groupby('industry')['rating'].mean().sort_values(ascending=False)
    bar = go.Figure(go.Bar(
        x=avg_rating_per_industry.index,
        y=avg_rating_per_industry.values,
        marker_color='rgb(55, 83, 109)'
    ))
    bar.update_layout(
        title=f"Average Rating per Industry in {city}",
        xaxis_title="Industry",
        yaxis_title="Average Rating"
    )

    box = go.Figure()
    for ind in df['industry'].unique():
        box.add_trace(go.Box(
            y=df[df['industry'] == ind]['rating'],
            name=ind
        ))
    box.update_layout(
        title=f"Rating Distribution by Industry in {city}",
        yaxis_title="Rating"
    )

    mean_val = df['rating'].astype(float).mean()
    median_val = df['rating'].astype(float).median()
    mean_median_fig = go.Figure()
    mean_median_fig.add_trace(go.Bar(
        x=['Mean', 'Median'],
        y=[mean_val, median_val],
        marker_color=['#636EFA', '#EF553B']
    ))
    mean_median_fig.update_layout(
        title=f"Mean vs Median Rating in {city}",
        yaxis_title="Rating"
    )

    pie_div = pie.to_html(full_html=False)
    bar_div = bar.to_html(full_html=False)
    box_div = box.to_html(full_html=False)
    mean_median_div = mean_median_fig.to_html(full_html=False)

    return render_template(
        "visualization.html",
        city=city,
        rating=rating_filter,
        visualization=visualization_stats,
        top50=top50,
        pie_div=pie_div,
        bar_div=bar_div,
        box_div=box_div,
        mean_median_div=mean_median_div
    )


if __name__ == "__main__":
    app.run(debug=True)
