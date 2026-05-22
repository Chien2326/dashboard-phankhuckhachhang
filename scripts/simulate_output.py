import pandas as pd
import numpy as np
from datetime import datetime

def simulate_enrichment():
    print("="*50)
    print("   SIMULATION: ENRICHED DATA OUTPUT (RFM + INSIGHTS)")
    print("="*50)
    
    # 1. Create sample raw data
    data = {
        'Customer ID': [13085.0, 13078.0, 15061.0, 12680.0],
        'Recency': [189, 738, 738, 0],
        'Frequency': [5, 4, 1, 1],
        'Monetary': [71.42, 14.42, 85.0, 48.6],
        'Total_Score': [14, 6, 6, 15],
        'Segment': ['VIP/Champions', 'At Risk', 'At Risk', 'VIP/Champions'],
        'Total_Products': [161, 40, 100, 28],
        'Avg_Basket_Size': [12.38, 10.0, 100.0, 9.33],
        'Top_Product': [
            '15CM CHRISTMAS GLASS BALL 20 LIGHTS', 
            'DOORMAT HOPE', 
            'POPCORN HOLDER', 
            'CIRCUS PARADE LUNCH BOX'
        ],
        'CLV': [137.9, 7.12, 42.04, 17739.0],
        'Churn_Risk': ['Medium', 'High', 'High', 'Low'],
        'AOV': [14.28, 3.61, 85.0, 48.6],
        'Purchase_Interval_Days': [47.0, 246.0, 0.0, 0.0],
        'Monetary_per_Product': [0.44, 0.36, 0.85, 1.74],
        'Value_Tier': ['Bronze', 'Bronze', 'Bronze', 'Bronze'],
        'Next_Action': [
            'Send personalized promotion',
            'Run win-back campaign',
            'Run win-back campaign',
            'Upsell premium products'
        ]
    }
    
    df = pd.DataFrame(data)
    
    # Display the results
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    
    print("\n[ENRICHED CUSTOMER SEGMENTS - GOLD STAGE]")
    print(df.to_string(index=False))
    
    print("\n" + "-"*50)
    print("✅ Logic Enrichment đã được tích hợp vào src/processing.py")
    print("✅ Các chỉ số mới: AOV, Purchase_Interval_Days, Monetary_per_Product, Value_Tier, Next_Action")
    print("="*50)

if __name__ == "__main__":
    simulate_enrichment()
