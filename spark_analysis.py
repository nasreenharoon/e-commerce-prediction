"""
============================================================
 Indian E-Commerce Customer Purchase Behavior Analysis
 Big Data Pipeline — Apache Spark + PySpark MLlib
============================================================
 Dataset  : indian_ecommerce_dataset.csv  (15,500 records)
 Columns  : order_id, customer_id, customer_name, gender,
            age, city, state, product_id, product_name,
            category, brand, price, discount_price,
            discount_percentage, rating, quantity, revenue,
            purchase_date, payment_method, order_status,
            session_duration_mins, pages_viewed,
            added_to_cart, cart_abandonment, device_type,
            purchased
============================================================
"""

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, IntegerType
from pyspark.sql.window import Window
from pyspark.ml.feature import VectorAssembler, StandardScaler, StringIndexer
from pyspark.ml.classification import RandomForestClassifier, GBTClassifier
from pyspark.ml.evaluation import BinaryClassificationEvaluator, MulticlassClassificationEvaluator
from pyspark.ml import Pipeline
import os

# ─────────────────────────────────────────────
#  1. Initialise Spark Session
# ─────────────────────────────────────────────
spark = SparkSession.builder \
    .appName("Indian E-Commerce Purchase Behavior Analysis") \
    .config("spark.sql.shuffle.partitions", "8") \
    .config("spark.driver.memory", "2g") \
    .master("local[*]") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

print("=" * 65)
print("  INDIAN E-COMMERCE — BIG DATA ANALYSIS WITH APACHE SPARK")
print(f"  Spark Version : {spark.version}")
print("=" * 65)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "indian_ecommerce_dataset.csv")

# ─────────────────────────────────────────────
#  2. Load Raw Dataset
# ─────────────────────────────────────────────
print("\n[STEP 1] Loading Indian E-Commerce dataset into Spark...")
df = spark.read.csv(DATA_PATH, header=True, inferSchema=True)

print(f"  Total Records : {df.count():,}")
print(f"  Total Columns : {len(df.columns)}")
print("  Schema:")
df.printSchema()

# ─────────────────────────────────────────────
#  3. Data Cleaning
# ─────────────────────────────────────────────
print("\n[STEP 2] Data Cleaning...")

# Cast numeric columns
df = df \
    .withColumn("revenue",               F.col("revenue").cast(DoubleType())) \
    .withColumn("price",                 F.col("price").cast(DoubleType())) \
    .withColumn("discount_price",        F.col("discount_price").cast(DoubleType())) \
    .withColumn("discount_percentage",   F.col("discount_percentage").cast(DoubleType())) \
    .withColumn("rating",                F.col("rating").cast(DoubleType())) \
    .withColumn("quantity",              F.col("quantity").cast(IntegerType())) \
    .withColumn("session_duration_mins", F.col("session_duration_mins").cast(DoubleType())) \
    .withColumn("pages_viewed",          F.col("pages_viewed").cast(IntegerType())) \
    .withColumn("added_to_cart",         F.col("added_to_cart").cast(IntegerType())) \
    .withColumn("cart_abandonment",      F.col("cart_abandonment").cast(IntegerType())) \
    .withColumn("purchased",             F.col("purchased").cast(IntegerType())) \
    .withColumn("age",                   F.col("age").cast(IntegerType()))

# Drop rows with null revenue
df = df.dropna(subset=["revenue", "city", "state", "category"])

# Parse purchase_date → extract month, year
df = df.withColumn("purchase_date", F.to_date(F.col("purchase_date"), "yyyy-MM-dd")) \
       .withColumn("month",  F.month("purchase_date")) \
       .withColumn("year",   F.year("purchase_date")) \
       .withColumn("dow",    F.dayofweek("purchase_date"))

print(f"  Records after cleaning : {df.count():,}")
df.show(3, truncate=True)

# ─────────────────────────────────────────────
#  4. Exploratory Analysis & Aggregations
# ─────────────────────────────────────────────

# A) Monthly Revenue
print("\n[STEP 3A] Monthly Revenue Trend:")
monthly = df.groupBy("month") \
            .agg(F.round(F.sum("revenue"), 2).alias("total_sales"),
                 F.count("order_id").alias("total_orders")) \
            .orderBy("month")
monthly.show()
monthly.toPandas().to_csv(os.path.join(BASE_DIR, "monthly_sales.csv"), index=False)

# B) Top Cities by Revenue
print("\n[STEP 3B] Top 10 Cities by Revenue:")
city_sales = df.groupBy("city") \
               .agg(F.round(F.sum("revenue"), 2).alias("city_revenue"),
                    F.count("order_id").alias("order_count")) \
               .orderBy(F.col("city_revenue").desc()) \
               .limit(10)
city_sales.show()
city_sales.toPandas().to_csv(os.path.join(BASE_DIR, "city_sales.csv"), index=False)

# C) Payment Method Usage
print("\n[STEP 3C] Payment Method Distribution:")
payment = df.groupBy("payment_method") \
            .agg(F.count("order_id").alias("count"),
                 F.round(F.sum("revenue"), 2).alias("payment_revenue")) \
            .orderBy(F.col("count").desc())
payment.show()
payment.toPandas().to_csv(os.path.join(BASE_DIR, "payment_usage.csv"), index=False)

# D) Top Product Categories
print("\n[STEP 3D] Top Product Categories by Revenue:")
categories = df.groupBy("category") \
               .agg(F.round(F.sum("revenue"), 2).alias("revenue"),
                    F.count("order_id").alias("orders"),
                    F.round(F.avg("rating"), 2).alias("avg_rating")) \
               .orderBy(F.col("revenue").desc())
categories.show()
categories.toPandas().to_csv(os.path.join(BASE_DIR, "top_products.csv"), index=False)

# E) Top States
print("\n[STEP 3E] Top States by Revenue:")
states = df.groupBy("state") \
           .agg(F.round(F.sum("revenue"), 2).alias("state_revenue"),
                F.count("order_id").alias("order_count")) \
           .orderBy(F.col("state_revenue").desc()) \
           .limit(10)
states.show()
states.toPandas().to_csv(os.path.join(BASE_DIR, "state_sales.csv"), index=False)

# F) Gender & Device Analysis
print("\n[STEP 3F] Gender Distribution:")
df.groupBy("gender").agg(F.count("order_id").alias("count"),
                          F.round(F.sum("revenue"), 2).alias("revenue")).show()

print("\n[STEP 3G] Device Type Usage:")
device = df.groupBy("device_type") \
           .agg(F.count("order_id").alias("count"),
                F.round(F.avg("session_duration_mins"), 2).alias("avg_session_mins")) \
           .orderBy(F.col("count").desc())
device.show()
device.toPandas().to_csv(os.path.join(BASE_DIR, "device_usage.csv"), index=False)

# G) Age Group Analysis
print("\n[STEP 3H] Age Group Purchase Analysis:")
df_age = df.withColumn("age_group",
    F.when(F.col("age") < 25, "18-24")
     .when(F.col("age") < 35, "25-34")
     .when(F.col("age") < 45, "35-44")
     .when(F.col("age") < 55, "45-54")
     .otherwise("55+"))

age_analysis = df_age.groupBy("age_group") \
    .agg(F.count("order_id").alias("orders"),
         F.round(F.sum("revenue"), 2).alias("revenue"),
         F.round(F.avg("purchased"), 2).alias("purchase_rate")) \
    .orderBy("age_group")
age_analysis.show()
age_analysis.toPandas().to_csv(os.path.join(BASE_DIR, "age_analysis.csv"), index=False)

# ─────────────────────────────────────────────
#  5. Feature Engineering for ML
# ─────────────────────────────────────────────
print("\n[STEP 4] Feature Engineering for PySpark MLlib...")

# Index categorical columns
gender_indexer   = StringIndexer(inputCol="gender",      outputCol="gender_idx",   handleInvalid="keep")
device_indexer   = StringIndexer(inputCol="device_type", outputCol="device_idx",   handleInvalid="keep")
payment_indexer  = StringIndexer(inputCol="payment_method", outputCol="payment_idx", handleInvalid="keep")
category_indexer = StringIndexer(inputCol="category",    outputCol="category_idx", handleInvalid="keep")

# Fill nulls on numeric features
ml_df = df.fillna({
    "session_duration_mins": 0,
    "pages_viewed": 0,
    "added_to_cart": 0,
    "cart_abandonment": 0,
    "discount_percentage": 0,
    "rating": 3.0
})

feature_cols = [
    "age", "price", "discount_percentage", "rating", "quantity",
    "session_duration_mins", "pages_viewed", "added_to_cart",
    "cart_abandonment", "month", "dow",
    "gender_idx", "device_idx", "payment_idx", "category_idx"
]

assembler = VectorAssembler(inputCols=feature_cols, outputCol="raw_features", handleInvalid="keep")
scaler    = StandardScaler(inputCol="raw_features", outputCol="features", withMean=False)

# Rename label column
ml_df = ml_df.withColumn("label", F.col("purchased").cast(DoubleType()))

# ─────────────────────────────────────────────
#  6. PySpark MLlib — Random Forest Classifier
# ─────────────────────────────────────────────
print("\n[STEP 5] Training PySpark MLlib Random Forest Classifier...")

rf = RandomForestClassifier(
    labelCol="label",
    featuresCol="features",
    numTrees=100,
    maxDepth=8,
    seed=42
)

pipeline = Pipeline(stages=[
    gender_indexer, device_indexer, payment_indexer, category_indexer,
    assembler, scaler, rf
])

train_df, test_df = ml_df.randomSplit([0.8, 0.2], seed=42)
print(f"  Training samples  : {train_df.count():,}")
print(f"  Test samples      : {test_df.count():,}")

spark_model = pipeline.fit(train_df)
predictions = spark_model.transform(test_df)

# Evaluation
auc_eval = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction")
acc_eval  = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="accuracy")

auc = auc_eval.evaluate(predictions)
acc = acc_eval.evaluate(predictions)

print(f"\n  [OK] AUC (Area Under ROC) : {auc:.4f}")
print(f"  [OK] Accuracy             : {acc:.4f}")

predictions.select("label","prediction","probability").show(10)

# Feature importance
rf_model = spark_model.stages[-1]
importances = list(zip(feature_cols, rf_model.featureImportances.toArray()))
importances.sort(key=lambda x: -x[1])
print("\n  Top Feature Importances (PySpark RF):")
for feat, imp in importances[:10]:
    bar = "#" * int(imp * 100)
    print(f"  {feat:<30} {bar} {imp:.4f}")

# ─────────────────────────────────────────────
#  7. Key Business KPI Summary
# ─────────────────────────────────────────────
print("\n" + "=" * 65)
print("  KEY BUSINESS INSIGHTS - INDIAN E-COMMERCE")
print("=" * 65)

total_rev   = df.agg(F.sum("revenue")).collect()[0][0]
total_ord   = df.count()
top_city    = df.groupBy("city").agg(F.sum("revenue").alias("r")).orderBy(F.col("r").desc()).first()
top_pay     = df.groupBy("payment_method").count().orderBy(F.col("count").desc()).first()
peak_month_r = monthly.orderBy(F.col("total_sales").desc()).first()
avg_rating  = df.agg(F.round(F.avg("rating"), 2)).collect()[0][0]
total_cust  = df.select("customer_id").distinct().count()
MONTHS = {1:"Jan",2:"Feb",3:"Mar",4:"Apr",5:"May",6:"Jun",
          7:"Jul",8:"Aug",9:"Sep",10:"Oct",11:"Nov",12:"Dec"}

print(f"  Total Revenue         : INR {total_rev:>15,.2f}")
print(f"  Total Orders          : {total_ord:>15,}")
print(f"  Unique Customers      : {total_cust:>15,}")
print(f"  Avg Product Rating    : {avg_rating:>15}")
print(f"  Top City              : {top_city['city']}")
print(f"  Top Payment Method    : {top_pay['payment_method']}")
print(f"  Peak Sales Month      : {MONTHS.get(peak_month_r['month'], 'N/A')} (INR {peak_month_r['total_sales']:,.2f})")
print(f"  ML AUC Score          : {auc:.4f}  |  Accuracy: {acc:.4f}")
print("=" * 65)
print("\n  All aggregated CSVs saved. Spark session complete!\n")

spark.stop()
