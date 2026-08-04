# ==========================================================
# Data Ingestion
# AI_ML Project - E-commerce Customer Intelligence
#
# Purpose:
# Read the raw Olist CSV files into pandas DataFrames.
# ==========================================================

import os
 
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

# ==========================================================
# Load Environment Variables
# ==========================================================

load_dotenv()

mysql_host = os.getenv("MYSQL_HOST")
mysql_port = os.getenv("MYSQL_PORT")
mysql_user = os.getenv("MYSQL_USER")
mysql_password = os.getenv("MYSQL_PASSWORD")
mysql_database = os.getenv("MYSQL_DATABASE")


# -----------------------------
# Load CSV files
# -----------------------------

customers = pd.read_csv("data/raw/olist_customers_dataset.csv")
geolocation = pd.read_csv("data/raw/olist_geolocation_dataset.csv")
order_items = pd.read_csv("data/raw/olist_order_items_dataset.csv")
payments = pd.read_csv("data/raw/olist_order_payments_dataset.csv")
reviews = pd.read_csv("data/raw/olist_order_reviews_dataset.csv")
orders = pd.read_csv("data/raw/olist_orders_dataset.csv")
products = pd.read_csv("data/raw/olist_products_dataset.csv")
sellers = pd.read_csv("data/raw/olist_sellers_dataset.csv")
category_translation = pd.read_csv(
    "data/raw/product_category_name_translation.csv"
)

# -----------------------------
# Verify data loading
# -----------------------------

datasets = {
    "Customers": customers,
    "Geolocation": geolocation,
    "Order Items": order_items,
    "Payments": payments,
    "Reviews": reviews,
    "Orders": orders,
    "Products": products,
    "Sellers": sellers,
    "Category Translation": category_translation,
}

# ==========================================================
# Verify Data Loading & Perform Data Validation
# ==========================================================

for dataset_name, dataframe in datasets.items():

    print("=" * 70)
    print(f"Dataset: {dataset_name}")
    print("=" * 70)

    print(f"\nRows: {dataframe.shape[0]}")
    print(f"Columns: {dataframe.shape[1]}")

    print("\nColumn Names:")
    print(dataframe.columns.tolist())

    print("\nData Types:")
    print(dataframe.dtypes)

    print("\nMissing Values:")
    print(dataframe.isnull().sum())

    print("\nDuplicate Rows:")
    print(dataframe.duplicated().sum())

    print("\nFirst Five Rows:")
    print(dataframe.head())

    print("\n")

# ==========================================================
# Connect to MySQL Database
# ==========================================================
database_url = URL.create(
    drivername="mysql+pymysql",
    username=mysql_user,
    password=mysql_password,
    host=mysql_host,
    port=int(mysql_port),
    database=mysql_database,
)

try:
    engine = create_engine(database_url)

    with engine.connect() as connection:
        result = connection.execute(text("SELECT DATABASE();"))
        connected_database = result.scalar()

    print("=" * 70)
    print("MySQL connection successful.")
    print(f"Connected database: {connected_database}")
    print("=" * 70)

except Exception as error:
    print("=" * 70)
    print("MySQL connection failed.")
    print(error)
    print("=" * 70)

# ==========================================================
# Load DataFrames into MySQL
# ==========================================================

table_mapping = {
    "customers": customers,
    "geolocation": geolocation,
    "order_items": order_items,
    "payments": payments,
    "reviews": reviews,
    "orders": orders,
    "products": products,
    "sellers": sellers,
    "category_translation": category_translation,
}

for table_name, dataframe in table_mapping.items():
    print(f"Loading {table_name} into MySQL...")

    dataframe.to_sql(
        name=table_name,
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=1000,
    )

    print(f"{table_name} loaded successfully.")

print("=" * 70)
print("All datasets were loaded into MySQL successfully.")
print("=" * 70)