import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

# Sector indices to test
tickers = {
    "NIFTY_ENERGY": "^CNXENERGY",
    "NIFTY_PSU_BANK": "^CNXPSUBANK",
    "NIFTY_AUTO": "^CNXAUTO",
    "NIFTY_REALTY": "^CNXREALTY",
    "NIFTY_INFRA": "^CNXINFRA",
    "BANK_NIFTY": "^NSEBANK",
    "NIFTY_IT": "^CNXIT",
    "NIFTY_PHARMA": "^CNXPHARMA",
    "NIFTY_FMCG": "^CNXFMCG",
    "NIFTY_METAL": "^CNXMETAL",  # Include for comparison
}

# Date Range (Last 10 Years)
end_date = datetime.today().strftime('%Y-%m-%d')
start_date = (datetime.today() - timedelta(days=365*10)).strftime('%Y-%m-%d')

all_data = []

print(f"Downloading {len(tickers)} sector indices...")
print()

for name, symbol in tickers.items():
    print(f"  {name}...", end=" ")
    try:
        df = yf.download(symbol, start=start_date, end=end_date, progress=False)

        if not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df[['Close', 'Volume']].copy()
            df['Symbol'] = name
            df.reset_index(inplace=True)
            df = df[['Date', 'Symbol', 'Close', 'Volume']]
            all_data.append(df)
            print(f"OK ({len(df)} rows)")
        else:
            print("NO DATA")

    except Exception as e:
        print(f"ERROR: {e}")

if all_data:
    final_df = pd.concat(all_data, ignore_index=True)
    final_df.to_csv('sector_indices_data.csv', index=False)
    print(f"\nSaved {len(final_df)} rows to sector_indices_data.csv")

    print("\nData summary:")
    for symbol in final_df['Symbol'].unique():
        subset = final_df[final_df['Symbol'] == symbol]
        print(f"  {symbol}: {subset['Date'].min().strftime('%Y-%m-%d')} to {subset['Date'].max().strftime('%Y-%m-%d')} ({len(subset)} days)")
