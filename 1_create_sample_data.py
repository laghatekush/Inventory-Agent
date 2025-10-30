"""
Generate sample inventory Excel file for testing the AI agent
Run this ONCE: python 1_create_sample_data.py
"""

import pandas as pd
from datetime import datetime, timedelta

print("🔧 Creating sample inventory data...\n")

# Create sample inventory data with realistic scenarios
data = {
    'batch_id': ['B001', 'B002', 'B003', 'B004', 'B005', 'B006', 'B007', 'B008'],
    
    'product_name': [
        'Jeera Powder', 
        'Coriander Seeds', 
        'Turmeric Powder',
        'Red Chili Powder',
        'Garam Masala',
        'Cumin Seeds',
        'Black Pepper',
        'Cardamom'
    ],
    
    'quantity': [5000, 3000, 2000, 4500, 1800, 3500, 2200, 1500],
    
    'expiry_date': [
        (datetime.now() + timedelta(days=15)).strftime('%Y-%m-%d'),   # HIGH alert
        (datetime.now() + timedelta(days=45)).strftime('%Y-%m-%d'),   # Safe
        (datetime.now() + timedelta(days=8)).strftime('%Y-%m-%d'),    # HIGH alert
        (datetime.now() + timedelta(days=25)).strftime('%Y-%m-%d'),   # MEDIUM alert
        (datetime.now() + timedelta(days=60)).strftime('%Y-%m-%d'),   # Safe
        (datetime.now() + timedelta(days=90)).strftime('%Y-%m-%d'),   # Safe
        (datetime.now() + timedelta(days=12)).strftime('%Y-%m-%d'),   # HIGH alert
        (datetime.now() + timedelta(days=120)).strftime('%Y-%m-%d')   # Safe
    ],
    
    'reorder_level': [1000, 500, 800, 1200, 600, 900, 700, 400],
    
    'current_stock': [800, 1200, 200, 450, 550, 250, 1800, 380],  # Some below reorder
    
    'unit_price': [250, 180, 320, 290, 450, 210, 680, 1200]
}

# Create DataFrame
df = pd.DataFrame(data)

# Save to Excel
df.to_excel('sample_inventory.xlsx', index=False, engine='openpyxl')

print("✅ sample_inventory.xlsx created successfully!\n")
print("=" * 60)
print("SAMPLE DATA PREVIEW:")
print("=" * 60)
print(df.to_string(index=False))

# Show what alerts will be triggered
print("\n" + "=" * 60)
print("EXPECTED ALERTS:")
print("=" * 60)

today = datetime.now()
expiry_count = 0
stock_count = 0

for idx, row in df.iterrows():
    expiry_date = datetime.strptime(row['expiry_date'], '%Y-%m-%d')
    days_left = (expiry_date - today).days
    
    # Expiry alerts
    if days_left <= 30:
        expiry_count += 1
        priority = "HIGH" if days_left <= 15 else "MEDIUM"
        value = row['quantity'] * row['unit_price']
        print(f"⚠️  [{priority}] EXPIRY: {row['product_name']}")
        print(f"    → Expires in {days_left} days | Value: ₹{value:,.0f}")
    
    # Stock alerts
    if row['current_stock'] < row['reorder_level']:
        stock_count += 1
        shortage = row['reorder_level'] - row['current_stock']
        stock_ratio = row['current_stock'] / row['reorder_level']
        priority = "HIGH" if stock_ratio < 0.5 else "MEDIUM"
        print(f"📉 [{priority}] LOW STOCK: {row['product_name']}")
        print(f"    → Current: {row['current_stock']} | Need: {row['reorder_level']} | Shortage: {shortage}")

print("\n" + "=" * 60)
print(f"SUMMARY: {expiry_count} Expiry Alerts + {stock_count} Stock Alerts")
print("=" * 60)
print("\n🚀 Now run: streamlit run 4_streamlit_app.py")