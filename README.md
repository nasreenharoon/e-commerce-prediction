# BharatCart Analytics — Indian E-Commerce Big Data Dashboard

BharatCart Analytics is an end-to-end Big Data Analytics and Machine Learning dashboard designed to analyze and predict customer purchase behavior in the Indian e-commerce market. The project features a distributed PySpark ETL pipeline, Scikit-learn Random Forest model training, a Flask REST API backend, and an interactive dark glassmorphic dashboard UI with Chart.js visualization.

---

## 🚀 Key Features

* **Big Data ETL Pipeline:** Powered by Apache Spark to ingest, clean, and engineer features (engagement score, discount ratio, age groups) from 15,500 customer purchase logs.
* **Predictive Machine Learning Model:** Implements a Random Forest Classifier trained on the balanced dataset (using SMOTE to handle class imbalance) to predict purchase probability with high accuracy.
* **Modern Premium Dashboard:** Sleek, responsive, dark glassmorphic UI showcasing:
  * 10+ interactive visualizations (Monthly Sales, City Revenue, State Sales, Payment Methods, Device Preference, Age Group Distributions, and Purchase Rates).
  * Key Performance Indicators (KPIs) showing total revenue, order count, top categories, cities, and payment modes.
* **Live AI Purchase Predictor:** Dynamic form inputs (age, gender, category, price, discount, rating, session duration, device type, payment method, cart status) that feed into the ML model for live probability calculations.
* **Customer ID Search & Autofill:** Allows users to query any historical customer ID (e.g. `CUST02921`, `CUST01683`, `CUST00582`) to autofill all form variables instantly.

---

## 📊 Dataset Schema

The historical dataset `indian_ecommerce_dataset.csv` contains 15,500 records with the following key attributes:
* **Demographics:** Customer ID, Name, Gender, Age, City, State
* **Transaction Details:** Product ID, Name, Category, Brand, Price, Discount Percentage, Quantity, Revenue, Purchase Date
* **Customer Behavior:** Session Duration, Pages Viewed, Added to Cart, Cart Abandonment, Device Type, Payment Method, Purchased (Target Label)

---

## 📂 Project Structure

```
├── app.py                         # Flask REST API & Web Server
├── train_model.py                 # PySpark / Scikit-learn ML Training Script
├── spark_analysis.py              # PySpark Big Data Analysis & ETL
├── requirements.txt               # Project Dependencies
├── indian_ecommerce_dataset.csv    # Raw Historical Dataset
├── purchase_prediction_model.pkl  # Trained Random Forest Model File
├── encoders.pkl                   # Categorical Label Encoders
├── templates/
│   └── index.html                 # Dashboard Webpage
└── static/
    ├── app.js                     # Dashboard Logic, Fetch, Chart.js & Autofill Handler
    └── style.css                  # Custom Glassmorphism Stylesheet
```

---

## 🛠️ Execution & Setup Steps

Follow these steps to run the project locally:

### 1. Prerequisites
Ensure you have the following installed:
* **Python 3.8+**
* **Java 8 or 11** (required by Apache Spark/PySpark)

### 2. Install Dependencies
Run the following command to install the required Python packages:
```bash
pip install -r requirements.txt
```

### 3. Train the Prediction Model (Optional)
If you need to retrain or generate the model and encoders:
```bash
python train_model.py
```
This script will perform SMOTE balancing, scale numeric features, train the Random Forest model, and save the binary model (`purchase_prediction_model.pkl`) and label encoders (`encoders.pkl`).

### 4. Run the Web Server & Dashboard
Start the Flask application:
```bash
python app.py
```
The server will start running on port `5050` by default.

### 5. Access the Web UI
Open your browser and navigate to:
[http://127.0.0.1:5050/](http://127.0.0.1:5050/)

---

## 🖥️ Live Dashboard & Predictions

### 📈 Dashboard Analytics
The dashboard automatically loads key Indian market analytics including:
* Monthly Sales trend line and dual-axis order counts.
* Geographic analysis showing revenue distributions across states and cities.
* Donut charts depicting device, payment, and age-group segmentations.

### 🧠 Live Predictions & Autofill
1. Scroll down to the **Live Purchase Prediction** section.
2. Click any of the try pills (`CUST02921`, `CUST01683`, etc.) or search for any valid Customer ID.
3. The dashboard will query the server cache, populate all sliders and inputs, and flash a green glow.
4. Click **Run AI Prediction** to fetch prediction probabilities and classification labels from the model.
