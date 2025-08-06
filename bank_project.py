import requests
import pandas as pd
import sqlite3
from bs4 import BeautifulSoup
from datetime import datetime
import os


def log_progress(message):
    """
    Log the progress of the code at different stages in a file 'code_log.txt'
    """
    timestamp = datetime.now().strftime('%Y-%h-%d-%H:%M:%S')
    with open('code_log.txt', 'a') as f:
        f.write(f'{timestamp} : {message}\n')


def extract():
    """
    Extract tabular information from the given URL under the heading 'By market capitalization'
    and save it to a dataframe.
    """
    log_progress('Preliminaries complete. Initiating ETL process')

    url = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'

    log_progress('Data extraction started')

    # Send GET request to the URL
    response = requests.get(url)
    soup = BeautifulSoup(response.content, 'html.parser')

    # Find the table under 'By market capitalization' heading
    # Look for the table that contains bank data
    tables = soup.find_all('table', {'class': 'wikitable'})

    # The first wikitable should be the one with market capitalization data
    target_table = tables[0]

    # Extract data from the table
    data = []
    rows = target_table.find_all('tr')

    # Skip the header row and extract data
    for row in rows[1:]:
        cols = row.find_all('td')
        if len(cols) >= 3:  # Ensure we have enough columns
            # Extract bank name (usually in the second column)
            name = cols[1].get_text().strip()
            # Extract market cap (usually in the third column)
            mc_usd = cols[2].get_text().strip()

            # Clean the market cap value - remove any non-numeric characters except decimal point
            mc_usd_clean = ''.join(c for c in mc_usd if c.isdigit() or c == '.')

            if name and mc_usd_clean:
                try:
                    data.append({
                        'Name': name,
                        'MC_USD_Billion': float(mc_usd_clean)
                    })
                except ValueError:
                    continue

    # Create DataFrame
    df = pd.DataFrame(data)

    log_progress('Data extraction completed. Initiating transformation process')

    return df


def transform(df):
    """
    Transform the dataframe by adding columns for Market Capitalization in GBP, EUR and INR,
    rounded to 2 decimal places, based on the exchange rate information.
    """
    log_progress('Data transformation started')

    # Load exchange rates from CSV
    exchange_rate_url = 'https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBMSkillsNetwork-PY0221EN-Coursera/labs/v2/exchange_rate.csv'
    exchange_rates = pd.read_csv(exchange_rate_url)

    # Extract exchange rates (assuming the CSV has columns 'Currency' and 'Rate')
    # Typical format: USD to other currencies
    rate_gbp = exchange_rates[exchange_rates['Currency'] == 'GBP']['Rate'].iloc[0]
    rate_eur = exchange_rates[exchange_rates['Currency'] == 'EUR']['Rate'].iloc[0]
    rate_inr = exchange_rates[exchange_rates['Currency'] == 'INR']['Rate'].iloc[0]

    # Add new columns with converted values
    df['MC_GBP_Billion'] = round(df['MC_USD_Billion'] * rate_gbp, 2)
    df['MC_EUR_Billion'] = round(df['MC_USD_Billion'] * rate_eur, 2)
    df['MC_INR_Billion'] = round(df['MC_USD_Billion'] * rate_inr, 2)

    log_progress('Data transformation completed. Initiating Loading process')

    return df


def load_to_csv(df, output_path='./Largest_banks_data.csv'):
    """
    Load the transformed dataframe to an output CSV file.
    """
    log_progress('Data loading to CSV started')

    df.to_csv(output_path, index=False)

    log_progress('Data loading to CSV completed')
    print(f"Data saved to {output_path}")


def load_to_db(df, db_name='Banks.db', table_name='Largest_banks'):
    """
    Load the transformed dataframe to an SQL database server as a table.
    """
    log_progress('Data loading to database started')

    # Connect to SQLite database
    conn = sqlite3.connect(db_name)

    # Load dataframe to database
    df.to_sql(table_name, conn, if_exists='replace', index=False)

    conn.close()

    log_progress('Data loading to database completed')
    print(f"Data loaded to database: {db_name}, table: {table_name}")


def run_queries(db_name='Banks.db', table_name='Largest_banks'):
    """
    Run queries on the database table and verify the output.
    """
    log_progress('Queries execution started')

    conn = sqlite3.connect(db_name)

    # Query 1: Print the contents of the entire table
    print("Query 1: All records in the table")
    query1 = f"SELECT * FROM {table_name}"
    result1 = pd.read_sql_query(query1, conn)
    print(result1.to_string())
    print("\n" + "=" * 80 + "\n")

    # Query 2: Print the average market capitalization of all the banks in Billion USD
    print("Query 2: Average market capitalization in Billion USD")
    query2 = f"SELECT AVG(MC_USD_Billion) as Average_MC_USD FROM {table_name}"
    result2 = pd.read_sql_query(query2, conn)
    print(f"Average Market Cap (USD): {result2['Average_MC_USD'].iloc[0]:.2f} Billion")
    print("\n" + "=" * 50 + "\n")

    # Query 3: Print only the names of the top 5 banks
    print("Query 3: Top 5 banks by market capitalization")
    query3 = f"SELECT Name FROM {table_name} ORDER BY MC_USD_Billion DESC LIMIT 5"
    result3 = pd.read_sql_query(query3, conn)
    print(result3.to_string(index=False))

    conn.close()

    log_progress('Queries execution completed')


def verify_log():
    """
    Verify that the log entries have been completed at all stages by checking
    the contents of the file 'code_log.txt'.
    """
    print("Contents of code_log.txt:")
    print("=" * 60)
    try:
        with open('code_log.txt', 'r') as f:
            content = f.read()
            print(content)
    except FileNotFoundError:
        print("Log file not found!")


# Main execution
if __name__ == "__main__":
    # Clear previous log file
    if os.path.exists('code_log.txt'):
        os.remove('code_log.txt')

    # Task 1: Initialize logging
    log_progress('ETL process started')

    # Task 2: Extract data
    df_extracted = extract()
    print("Extracted Data:")
    print(df_extracted.head())
    print(f"Shape: {df_extracted.shape}")
    print("\n" + "=" * 60 + "\n")

    # Task 3: Transform data
    df_transformed = transform(df_extracted)
    print("Transformed Data:")
    print(df_transformed.head())
    print(f"Shape: {df_transformed.shape}")
    print("\n" + "=" * 60 + "\n")

    # Task 4: Load to CSV
    load_to_csv(df_transformed)

    # Task 5: Load to database
    load_to_db(df_transformed)

    # Task 6: Run queries
    run_queries()

    # Task 7: Verify log
    print("\n" + "=" * 60 + "\n")
    verify_log()

    log_progress('ETL process completed successfully')