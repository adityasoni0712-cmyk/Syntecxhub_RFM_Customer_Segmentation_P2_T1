"""
Syntecxhub Data Analysis Internship - Project 1: Customer Segmentation using RFM Analysis
STEP 1: Clean and prepare the transactional customer data

Input : AdventureWorksDW.xlsx  (sheets FactInternetSales, DimCustomer, DimGeography, DimProduct)
Output: data/clean_sales.csv      (one row per order line)
        data/clean_customers.csv  (one row per customer)

Run:  python 01_prepare_data.py  path/to/AdventureWorksDW.xlsx
(The two cleaned CSVs are already included, so you can skip this step and run 02_rfm_analysis.py.)
"""
import sys

import pandas as pd

SRC = sys.argv[1] if len(sys.argv) > 1 else "data/AdventureWorksDW.xlsx"

sales = pd.read_excel(SRC, sheet_name="FactInternetSales")
cust = pd.read_excel(SRC, sheet_name="DimCustomer")
geo = pd.read_excel(SRC, sheet_name="DimGeography")
prod = pd.read_excel(SRC, sheet_name="DimProduct")
print("Loaded: sales", sales.shape, "| customers", cust.shape, "| geography", geo.shape, "| products", prod.shape)

# ------------------------------------------------------------------ CLEAN SALES
before = len(sales)
sales = sales[["CustomerKey", "SalesOrderNumber", "SalesOrderLineNumber", "OrderDate", "ProductKey", "SalesAmount"]].copy()
print("\n-- Sales checks --")
print("Missing values:\n", sales.isnull().sum().to_string())
sales["OrderDate"] = pd.to_datetime(sales["OrderDate"], errors="coerce")
sales = sales.dropna(subset=["CustomerKey", "OrderDate", "SalesAmount", "SalesOrderNumber"])
sales = sales.drop_duplicates(subset=["SalesOrderNumber", "SalesOrderLineNumber"])
sales = sales[sales["SalesAmount"] > 0]
sales["CustomerKey"] = sales["CustomerKey"].astype(int)
sales["SalesAmount"] = sales["SalesAmount"].round(2)
print(f"Rows before: {before:,} | after cleaning: {len(sales):,} (removed {before - len(sales)})")

# product names so we can analyse what each segment buys
sales = sales.merge(prod[["ProductKey", "EnglishProductName"]].rename(columns={"EnglishProductName": "ProductName"}),
                    on="ProductKey", how="left")

# ------------------------------------------------------------------ CLEAN CUSTOMERS
cust = cust.merge(geo[["GeographyKey", "City", "EnglishCountryRegionName"]], on="GeographyKey", how="left")
cust = cust.rename(columns={"EnglishCountryRegionName": "Country"})
cust = cust[["CustomerKey", "FirstName", "LastName", "EmailAddress", "Gender", "MaritalStatus",
             "BirthDate", "YearlyIncome", "City", "Country"]].drop_duplicates("CustomerKey")
cust["BirthDate"] = pd.to_datetime(cust["BirthDate"], errors="coerce")
print("\n-- Customer checks --")
print("Customers:", len(cust), "| missing values:", int(cust.isnull().sum().sum()))
print("Customers in sales but not in customer table:", len(set(sales.CustomerKey) - set(cust.CustomerKey)))

sales.to_csv("data/clean_sales.csv", index=False)
cust.to_csv("data/clean_customers.csv", index=False)
print("\nSaved data/clean_sales.csv and data/clean_customers.csv")
