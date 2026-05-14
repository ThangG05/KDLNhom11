import pandas as pd
from sqlalchemy import create_engine
import urllib

# 1. Cập nhật chuỗi kết nối (Đảm bảo DATABASE khớp với tên bạn đã tạo)
params = urllib.parse.quote_plus(
    r'DRIVER={ODBC Driver 17 for SQL Server};'
    r'SERVER=DESKTOP-HIHKFR7\SQLEXPRESS;' 
    r'DATABASE=KDLNhom11;' # Cập nhật tên DB mới
    r'Trusted_Connection=yes;'
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

file_path = 'Data/Nike_US_Sales_Datasets.xlsx'
df_raw = pd.read_excel(file_path)

def load_dim_sales_method():
    dim_sm = df_raw[['Sales Method']].drop_duplicates().reset_index(drop=True)
    dim_sm.columns = ['SalesMethod']
    dim_sm.to_sql('Dim_SalesMethod', con=engine, if_exists='append', index=False)
    print("Done: Dim_SalesMethod")

def load_dim_location():
    dim_loc = df_raw[['Region', 'State', 'City']].drop_duplicates().reset_index(drop=True)
    dim_loc.to_sql('Dim_Location', con=engine, if_exists='append', index=False)
    print("Done: Dim_Location")

def load_dim_product():
    dim_prod = df_raw[['Product ID', 'Product Name', 'Brand']].drop_duplicates().reset_index(drop=True)
    dim_prod.columns = ['ProductID', 'ProductName', 'Brand']
    dim_prod.to_sql('Dim_Product', con=engine, if_exists='append', index=False)
    print("Done: Dim_Product")

def load_dim_date():
    df_raw['Invoice Date'] = pd.to_datetime(df_raw['Invoice Date'])
    unique_dates = pd.Series(df_raw['Invoice Date'].unique())
    dim_date = pd.DataFrame({'FullDate': unique_dates})
    dim_date['DateKey'] = dim_date['FullDate'].dt.strftime('%Y%m%d').astype(int)
    dim_date['Day'] = dim_date['FullDate'].dt.day
    dim_date['Month'] = dim_date['FullDate'].dt.month
    dim_date['Quarter'] = dim_date['FullDate'].dt.quarter
    dim_date['Year'] = dim_date['FullDate'].dt.year
    dim_date['DayOfWeek'] = dim_date['FullDate'].dt.day_name()
    dim_date['IsWeekend'] = dim_date['FullDate'].dt.dayofweek.isin([5, 6]).astype(int)
    dim_date.to_sql('Dim_Date', con=engine, if_exists='append', index=False)
    print("Done: Dim_Date")

def load_fact_sales():
    sql_loc = pd.read_sql("SELECT LocationKey, Region, State, City FROM Dim_Location", engine)
    sql_prod = pd.read_sql("SELECT ProductKey, ProductID FROM Dim_Product", engine)
    sql_method = pd.read_sql("SELECT MethodKey, SalesMethod FROM Dim_SalesMethod", engine)
    fact = df_raw.copy()
    fact['Total Sales'] = fact['Operating Profit'] / fact['Operating Margin'].replace(0, 1)
    fact['Invoice Date'] = pd.to_datetime(fact['Invoice Date'])
    fact['DateKey'] = fact['Invoice Date'].dt.strftime('%Y%m%d').astype(int)
    fact = fact.merge(sql_loc, on=['Region', 'State', 'City'], how='left')
    fact = fact.merge(sql_prod, left_on='Product ID', right_on='ProductID', how='left')
    fact = fact.merge(sql_method, left_on='Sales Method', right_on='SalesMethod', how='left')
    fact_final = fact[[
        'DateKey', 'LocationKey', 'ProductKey', 'MethodKey',
        'Units Sold', 'Total Sales', 'Operating Profit', 'Operating Margin'
    ]].drop_duplicates(subset=['DateKey', 'LocationKey', 'ProductKey', 'MethodKey'])
    fact_final.columns = [
        'DateKey', 'LocationKey', 'ProductKey', 'MethodKey',
        'Units_Sold', 'Total_Sales', 'Operating_Profit', 'Operating_Margin'
    ]
    fact_final.to_sql('Fact_Sales', con=engine, if_exists='append', index=False)
    print(f"Done: Fact_Sales ({len(fact_final)} records)")

if __name__ == "__main__":
    # Lưu ý: Phải chạy các bảng Dim trước khi chạy bảng Fact 
    #load_dim_location()
    #load_dim_sales_method()
    #load_dim_product()
    #load_dim_date()
    load_fact_sales()