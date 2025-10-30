"""
MAIN STREAMLIT APP - Inventory AI Agent Dashboard
Run: streamlit run 4_streamlit_app.py
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import os

# Import our agent and email functions
from agent import run_inventory_agent
from gmail_sender import send_inventory_alert

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="Inventory AI Agent",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== CUSTOM CSS ====================
st.markdown("""
<style>
    /* Main header styling */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 30px;
    }
    
    /* Alert cards */
    .alert-high {
        background-color: #ffebee;
        border-left: 5px solid #d32f2f;
        padding: 15px;
        margin: 10px 0;
        border-radius: 5px;
        color: #1a1a1a;
    }
    
    .alert-high h4 {
        color: #d32f2f;
        margin-top: 0;
    }
    
    .alert-medium {
        background-color: #fff3e0;
        border-left: 5px solid #ff9800;
        padding: 15px;
        margin: 10px 0;
        border-radius: 5px;
        color: #1a1a1a;
    }
    
    .alert-medium h4 {
        color: #ff9800;
        margin-top: 0;
    }
    
    /* Metric cards */
    .metric-card {
        background: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        text-align: center;
    }
    
    /* Success box */
    .success-box {
        background: #e8f5e9;
        border-left: 5px solid #4caf50;
        padding: 15px;
        margin: 20px 0;
        border-radius: 5px;
        color: #1a1a1a;
    }
    
    .success-box strong {
        color: #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# ==================== HEADER ====================
st.markdown("""
<div class="main-header">
    <h1>📦 Inventory AI Agent</h1>
    <p>Automatic Expiry & Stockout Detection Powered by LangGraph + OpenAI</p>
</div>
""", unsafe_allow_html=True)

# ==================== SIDEBAR ====================
with st.sidebar:
    st.header("⚙️ Configuration")
    
    st.markdown("---")
    
    # Email settings
    st.subheader("📧 Email Alert Settings")
    enable_email = st.checkbox("Enable Email Alerts", value=False)
    
    recipient_email = st.text_input(
        "Recipient Email",
        placeholder="sales@company.com",
        help="Email address to receive alerts"
    )
    
    st.markdown("---")
    
    # File upload section
    st.subheader("📁 Upload Inventory Data")
    
    uploaded_file = st.file_uploader(
        "Choose Excel file",
        type=['xlsx', 'xls'],
        help="Upload your inventory Excel file"
    )
    
    # Show required format
    with st.expander("📋 Required Columns"):
        st.markdown("""
        Your Excel must have:
        - `batch_id`
        - `product_name`
        - `quantity`
        - `expiry_date`
        - `reorder_level`
        - `current_stock`
        - `unit_price`
        """)
    
    # Download template
    st.markdown("---")
    if os.path.exists("sample_inventory.xlsx"):
        with open("sample_inventory.xlsx", "rb") as file:
            st.download_button(
                label="📥 Download Template",
                data=file,
                file_name="inventory_template.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
    
    st.markdown("---")
    st.caption("💡 Powered by LangGraph")

# ==================== MAIN CONTENT ====================

if uploaded_file is not None:
    
    # Save uploaded file temporarily
    temp_file = "temp_inventory.xlsx"
    with open(temp_file, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    # Show file info
    st.info(f"📂 File uploaded: {uploaded_file.name}")
    
    # Analyze button
    if st.button("🤖 Run AI Analysis", type="primary", use_container_width=True):
        
        with st.spinner("🤖 AI Agent is analyzing your inventory..."):
            try:
                # Run the LangGraph agent
                results = run_inventory_agent(temp_file)
                
                # Check for validation errors
                if results["validation_errors"]:
                    st.error("❌ Data Validation Failed")
                    for error in results["validation_errors"]:
                        st.warning(f"⚠️ {error}")
                    st.stop()
                
                # Store results in session state
                st.session_state['results'] = results
                st.session_state['analyzed'] = True
                st.session_state['filename'] = uploaded_file.name
                
                st.success("✅ Analysis Complete!")
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Analysis failed: {str(e)}")
                st.exception(e)
    
    # Display results if analysis is done
    if st.session_state.get('analyzed'):
        
        results = st.session_state['results']
        
        st.markdown("---")
        
        # Executive Summary
        st.markdown("### 📊 Executive Summary")
        st.markdown(f"""
        <div class="success-box">
            <strong>{results['summary']['executive_summary']}</strong>
        </div>
        """, unsafe_allow_html=True)
        
        # Metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="🚨 Total Alerts",
                value=results['summary']['total_alerts'],
                help="Total number of alerts detected"
            )
        
        with col2:
            st.metric(
                label="⚠️ Expiry Alerts",
                value=results['summary']['expiry_count'],
                delta=f"-{results['summary']['expiry_count']} items" if results['summary']['expiry_count'] > 0 else "All good",
                delta_color="inverse"
            )
        
        with col3:
            st.metric(
                label="📉 Stock Alerts",
                value=results['summary']['stock_count'],
                delta=f"-{results['summary']['stock_count']} items" if results['summary']['stock_count'] > 0 else "All good",
                delta_color="inverse"
            )
        
        with col4:
            st.metric(
                label="💰 Value at Risk",
                value=f"₹{results['summary']['value_at_risk']:,.0f}",
                help="Total value of products at risk"
            )
        
        st.markdown("---")
        
        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs([
            "⚠️ Expiry Alerts", 
            "📉 Stock Alerts", 
            "📊 Raw Data",
            "📧 Send Alerts"
        ])
        
        # ========== TAB 1: EXPIRY ALERTS ==========
        with tab1:
            if results['expiry_alerts']:
                st.markdown(f"### Found {len(results['expiry_alerts'])} Products Nearing Expiry")
                
                for i, alert in enumerate(results['expiry_alerts'], 1):
                    priority_class = "alert-high" if alert['priority'] == "HIGH" else "alert-medium"
                    
                    st.markdown(f"""
                    <div class="{priority_class}">
                        <h4>#{i} - {alert['priority']} PRIORITY</h4>
                        <strong>🏷️ Product:</strong> {alert['product']}<br>
                        <strong>📦 Batch ID:</strong> {alert['batch_id']}<br>
                        <strong>📊 Quantity:</strong> {alert['quantity']:,} units<br>
                        <strong>⏰ Days to Expiry:</strong> {alert['days_left']} days<br>
                        <strong>💰 Value at Risk:</strong> ₹{alert['value']:,.0f}<br>
                        <strong>🎯 AI Recommendation:</strong> {alert['action']}
                    </div>
                    """, unsafe_allow_html=True)
                
                # Chart: Days to expiry
                st.markdown("#### 📈 Expiry Timeline Chart")
                expiry_df = pd.DataFrame(results['expiry_alerts'])
                chart_data = expiry_df[['product', 'days_left']].set_index('product')
                st.bar_chart(chart_data, color="#ff6b6b")
                
            else:
                st.success("✅ Great news! No products are expiring in the next 30 days.")
        
        # ========== TAB 2: STOCK ALERTS ==========
        with tab2:
            if results['stock_alerts']:
                st.markdown(f"### Found {len(results['stock_alerts'])} Low Stock Items")
                
                for i, alert in enumerate(results['stock_alerts'], 1):
                    priority_class = "alert-high" if alert['priority'] == "HIGH" else "alert-medium"
                    
                    st.markdown(f"""
                    <div class="{priority_class}">
                        <h4>#{i} - {alert['priority']} PRIORITY</h4>
                        <strong>🏷️ Product:</strong> {alert['product']}<br>
                        <strong>📊 Current Stock:</strong> {alert['current_stock']:,} units<br>
                        <strong>⚠️ Reorder Level:</strong> {alert['reorder_level']:,} units<br>
                        <strong>📉 Shortage:</strong> {alert['shortage']:,} units<br>
                        <strong>🎯 AI Recommendation:</strong> {alert['action']}
                    </div>
                    """, unsafe_allow_html=True)
                
                # Chart: Stock levels comparison
                st.markdown("#### 📈 Stock Levels vs Reorder Points")
                stock_df = pd.DataFrame(results['stock_alerts'])
                chart_data = stock_df[['product', 'current_stock', 'reorder_level']].set_index('product')
                st.bar_chart(chart_data)
                
            else:
                st.success("✅ All products have sufficient stock levels.")
        
        # ========== TAB 3: RAW DATA ==========
        with tab3:
            st.markdown("### 📊 Uploaded Inventory Data")
            
            df = pd.read_excel(temp_file)
            st.dataframe(df, use_container_width=True, height=400)
            
            # Download alerts as CSV
            if results['expiry_alerts'] or results['stock_alerts']:
                st.markdown("#### 📥 Download Alert Report")
                
                alerts_list = []
                
                for alert in results['expiry_alerts']:
                    alerts_list.append({
                        'Type': 'Expiry',
                        'Priority': alert['priority'],
                        'Product': alert['product'],
                        'Batch_ID': alert.get('batch_id', 'N/A'),
                        'Days_Left': alert.get('days_left', 'N/A'),
                        'Value': alert.get('value', 0),
                        'Action': alert['action']
                    })
                
                for alert in results['stock_alerts']:
                    alerts_list.append({
                        'Type': 'Stock',
                        'Priority': alert['priority'],
                        'Product': alert['product'],
                        'Batch_ID': 'N/A',
                        'Days_Left': 'N/A',
                        'Value': 0,
                        'Action': alert['action']
                    })
                
                alerts_df = pd.DataFrame(alerts_list)
                csv = alerts_df.to_csv(index=False)
                
                st.download_button(
                    label="📥 Download Alerts (CSV)",
                    data=csv,
                    file_name=f"inventory_alerts_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
        
        # ========== TAB 4: EMAIL ALERTS ==========
        with tab4:
            st.markdown("### 📧 Send Alert Notifications")
            
            if not enable_email:
                st.warning("⚠️ Email alerts are disabled. Enable them in the sidebar to send notifications.")
            elif not recipient_email:
                st.warning("⚠️ Please enter a recipient email address in the sidebar.")
            else:
                st.info(f"📬 Ready to send alerts to: **{recipient_email}**")
                
                col1, col2 = st.columns([3, 1])
                
                with col2:
                    if st.button("📨 Send Email", type="primary", use_container_width=True):
                        
                        with st.spinner("Sending email..."):
                            success, message = send_inventory_alert(results, recipient_email)
                            
                            if success:
                                st.success(f"✅ {message}")
                                st.balloons()
                            else:
                                st.error(f"❌ {message}")
                
                with col1:
                    st.markdown("""
                    **Email will include:**
                    - Executive summary
                    - All expiry alerts with recommendations
                    - All stock alerts with recommendations
                    - Summary statistics
                    """)
    
    # Clean up temp file
    if os.path.exists(temp_file):
        try:
            os.remove(temp_file)
        except:
            pass

else:
    # ========== LANDING PAGE (No file uploaded) ==========
    
    st.markdown("""
    ## 👋 Welcome to the Inventory AI Agent
    
    This intelligent agent helps FMCG companies prevent stock expiry and stockouts automatically.
    
    ### 🎯 What This Agent Does:
    
    - ⚠️ **Detects near-expiry products** (within 30 days)
    - 📉 **Identifies low stock situations** (below reorder levels)
    - 🤖 **Generates AI-powered action recommendations**
    - 📧 **Sends automatic email alerts** to your team
    - 💰 **Calculates value at risk** for expiring inventory
    
    ### 🚀 How to Use:
    
    1. **Upload your inventory Excel file** using the sidebar
    2. Click the **"Run AI Analysis"** button
    3. Review alerts and AI-generated action recommendations
    4. Send email notifications to your team
    
    ### 📋 Excel File Requirements:
    
    Your Excel file must contain these columns:
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        - `batch_id` - Unique batch identifier
        - `product_name` - Product name
        - `quantity` - Total quantity in batch
        - `expiry_date` - Expiry date (YYYY-MM-DD)
        """)
    
    with col2:
        st.markdown("""
        - `reorder_level` - Minimum stock threshold
        - `current_stock` - Current stock level
        - `unit_price` - Price per unit (₹)
        """)
    
    st.markdown("---")
    
    # Show sample data if available
    if os.path.exists("sample_inventory.xlsx"):
        st.markdown("### 📊 Sample Data Preview")
        sample_df = pd.read_excel("sample_inventory.xlsx")
        st.dataframe(sample_df.head(5), use_container_width=True)
    
    st.markdown("---")
    
    # Feature highlights
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        #### 🤖 AI-Powered
        Uses OpenAI GPT-4 to generate smart recommendations for each alert
        """)
    
    with col2:
        st.markdown("""
        #### ⚡ Real-Time
        Instant analysis and alerts within seconds of uploading your data
        """)
    
    with col3:
        st.markdown("""
        #### 📧 Automated
        Send professional email alerts to your team with one click
        """)

# ==================== FOOTER ====================
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666; padding: 20px;'>
    <p><strong>Inventory AI Agent</strong> | Powered by LangGraph + OpenAI GPT-4</p>
    <p style='font-size: 12px;'>Built for mid-sized FMCG companies • Report Generated: {}</p>
</div>
""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)