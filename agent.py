"""
LangGraph AI Agent for Inventory Management
Detects expiry and stockout risks, generates AI recommendations
"""

import os
from datetime import datetime, timedelta
from typing import TypedDict, Literal
import pandas as pd
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Agent State Definition
class InventoryState(TypedDict):
    """State passed between nodes in the workflow"""
    raw_data: pd.DataFrame
    expiry_alerts: list[dict]
    stock_alerts: list[dict]
    validation_errors: list[str]
    summary: dict
    next_action: str

# Initialize OpenAI LLM
llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0,
    api_key=os.getenv("OPENAI_API_KEY")
)


# ==================== NODE 1: DATA INGESTION ====================
def ingest_and_validate(state: InventoryState) -> InventoryState:
    """Load and validate Excel data"""
    print("📥 Node 1: Ingesting data...")
    
    df = state["raw_data"]
    errors = []
    
    # Required columns
    required_cols = [
        "batch_id", "product_name", "quantity", "expiry_date",
        "reorder_level", "current_stock", "unit_price"
    ]
    
    # Check for missing columns
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
        state["validation_errors"] = errors
        state["next_action"] = "error"
        return state
    
    # Convert expiry_date to datetime
    try:
        df["expiry_date"] = pd.to_datetime(df["expiry_date"], errors='coerce')
        if df["expiry_date"].isnull().any():
            errors.append("Some expiry dates are invalid")
    except Exception as e:
        errors.append(f"Date conversion failed: {str(e)}")
    
    # Convert numeric columns
    numeric_cols = ["quantity", "current_stock", "reorder_level", "unit_price"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        if df[col].isnull().any():
            errors.append(f"Invalid numbers found in {col}")
    
    # Check for critical nulls
    if df[required_cols].isnull().any().any():
        errors.append("Missing values detected in data")
    
    state["raw_data"] = df
    state["validation_errors"] = errors
    state["next_action"] = "error" if errors else "analyze"
    
    print(f"✅ Validation complete. Errors: {len(errors)}")
    return state


# ==================== NODE 2: EXPIRY ANALYSIS ====================
def analyze_expiry_risk(state: InventoryState) -> InventoryState:
    """Detect products nearing expiry (30 days threshold)"""
    print("⚠️  Node 2: Analyzing expiry risks...")
    
    df = state["raw_data"]
    today = datetime.now()
    threshold = today + timedelta(days=30)
    
    # Filter expiring items
    expiring = df[df["expiry_date"] <= threshold].copy()
    expiring["days_to_expiry"] = (expiring["expiry_date"] - today).dt.days
    expiring["value_at_risk"] = expiring["quantity"] * expiring["unit_price"]
    
    alerts = []
    
    for _, row in expiring.iterrows():
        # Determine priority
        days_left = int(row['days_to_expiry'])
        priority = "HIGH" if days_left <= 15 else "MEDIUM"
        
        # Generate AI action suggestion
        prompt = f"""You are an inventory manager. A product is expiring soon.

Product: {row['product_name']}
Batch ID: {row['batch_id']}
Quantity: {row['quantity']} units
Days to expiry: {days_left}
Total value: ₹{row['value_at_risk']:,.0f}

Suggest ONE specific action to clear this stock (promotion/discount/bundle deal).
Keep it under 15 words. Be practical and direct."""

        try:
            suggestion = llm.invoke(prompt).content.strip()
        except Exception as e:
            suggestion = f"Run clearance sale at 20-30% discount"
        
        alerts.append({
            "type": "EXPIRY",
            "priority": priority,
            "product": row['product_name'],
            "batch_id": row['batch_id'],
            "quantity": int(row['quantity']),
            "days_left": days_left,
            "value": float(row['value_at_risk']),
            "action": suggestion
        })
    
    state["expiry_alerts"] = alerts
    print(f"✅ Found {len(alerts)} expiry alerts")
    return state


# ==================== NODE 3: STOCK ANALYSIS ====================
def analyze_stock_levels(state: InventoryState) -> InventoryState:
    """Detect low stock situations"""
    print("📉 Node 3: Analyzing stock levels...")
    
    df = state["raw_data"]
    
    # Filter low stock items
    low_stock = df[df["current_stock"] < df["reorder_level"]].copy()
    low_stock["shortage"] = low_stock["reorder_level"] - low_stock["current_stock"]
    low_stock["stock_ratio"] = low_stock["current_stock"] / low_stock["reorder_level"]
    
    alerts = []
    
    for _, row in low_stock.iterrows():
        # Determine priority based on how low the stock is
        stock_ratio = row['stock_ratio']
        priority = "HIGH" if stock_ratio < 0.5 else "MEDIUM"
        
        # Generate AI reorder recommendation
        prompt = f"""You are a procurement manager. A product is running low on stock.

Product: {row['product_name']}
Current stock: {row['current_stock']} units
Reorder level: {row['reorder_level']} units
Shortage: {row['shortage']} units

Suggest reorder quantity and urgency timeline.
Keep it under 15 words. Be specific with numbers."""

        try:
            recommendation = llm.invoke(prompt).content.strip()
        except Exception as e:
            recommendation = f"Reorder {int(row['shortage'] * 1.5)} units within 3-5 days"
        
        alerts.append({
            "type": "STOCKOUT",
            "priority": priority,
            "product": row['product_name'],
            "current_stock": int(row['current_stock']),
            "reorder_level": int(row['reorder_level']),
            "shortage": int(row['shortage']),
            "action": recommendation
        })
    
    state["stock_alerts"] = alerts
    print(f"✅ Found {len(alerts)} stock alerts")
    return state


# ==================== NODE 4: SUMMARY GENERATION ====================
def generate_executive_summary(state: InventoryState) -> InventoryState:
    """Create AI-powered executive summary"""
    print("📊 Node 4: Generating summary...")
    
    expiry_count = len(state["expiry_alerts"])
    stock_count = len(state["stock_alerts"])
    
    total_risk = sum(alert["value"] for alert in state["expiry_alerts"])
    high_priority = sum(
        1 for alert in state["expiry_alerts"] + state["stock_alerts"]
        if alert["priority"] == "HIGH"
    )
    
    # Generate AI executive summary
    prompt = f"""Write a brief executive summary for management:

Inventory Analysis Results:
- {expiry_count} products nearing expiry (total value at risk: ₹{total_risk:,.0f})
- {stock_count} products below reorder level
- {high_priority} high-priority alerts requiring immediate action

Write 2-3 sentences summarizing the situation and urgency. Be professional and direct."""

    try:
        executive_summary = llm.invoke(prompt).content.strip()
    except Exception as e:
        executive_summary = f"Critical inventory issues detected: {expiry_count} expiry risks worth ₹{total_risk:,.0f} and {stock_count} stockout risks. Immediate action required on {high_priority} high-priority items."
    
    state["summary"] = {
        "total_alerts": expiry_count + stock_count,
        "expiry_count": expiry_count,
        "stock_count": stock_count,
        "high_priority_count": high_priority,
        "value_at_risk": total_risk,
        "executive_summary": executive_summary,
        "generated_at": datetime.now().isoformat()
    }
    
    print("✅ Summary generated")
    return state


# ==================== ROUTER ====================
def route_next_step(state: InventoryState) -> Literal["analyze", "error", "end"]:
    """Decide next step based on validation"""
    if state.get("validation_errors"):
        return "error"
    if state.get("next_action") == "analyze":
        return "analyze"
    return "end"


# ==================== BUILD LANGGRAPH WORKFLOW ====================
def create_inventory_agent():
    """Construct the LangGraph workflow"""
    
    workflow = StateGraph(InventoryState)
    
    # Add nodes
    workflow.add_node("ingest", ingest_and_validate)
    workflow.add_node("analyze_expiry", analyze_expiry_risk)
    workflow.add_node("analyze_stock", analyze_stock_levels)
    workflow.add_node("summarize", generate_executive_summary)
    
    # Set entry point
    workflow.set_entry_point("ingest")
    
    # Add conditional routing after ingestion
    workflow.add_conditional_edges(
        "ingest",
        route_next_step,
        {
            "analyze": "analyze_expiry",
            "error": END,
            "end": END
        }
    )
    
    # Linear flow after validation
    workflow.add_edge("analyze_expiry", "analyze_stock")
    workflow.add_edge("analyze_stock", "summarize")
    workflow.add_edge("summarize", END)
    
    return workflow.compile()


# ==================== MAIN EXECUTION FUNCTION ====================
def run_inventory_agent(excel_file_path: str) -> dict:
    """
    Main function to run the complete agent workflow
    
    Args:
        excel_file_path: Path to Excel inventory file
        
    Returns:
        dict with expiry_alerts, stock_alerts, summary, validation_errors
    """
    
    print("\n" + "="*60)
    print("🤖 INVENTORY AI AGENT - STARTING ANALYSIS")
    print("="*60 + "\n")
    
    # Load Excel data
    df = pd.read_excel(excel_file_path)
    print(f"📂 Loaded {len(df)} products from {excel_file_path}\n")
    
    # Initialize state
    initial_state = {
        "raw_data": df,
        "expiry_alerts": [],
        "stock_alerts": [],
        "validation_errors": [],
        "summary": {},
        "next_action": ""
    }
    
    # Create and run agent
    agent = create_inventory_agent()
    result = agent.invoke(initial_state)
    
    print("\n" + "="*60)
    print("✅ ANALYSIS COMPLETE")
    print("="*60)
    print(f"Expiry Alerts: {len(result['expiry_alerts'])}")
    print(f"Stock Alerts: {len(result['stock_alerts'])}")
    print(f"Validation Errors: {len(result['validation_errors'])}")
    print("="*60 + "\n")
    
    return {
        "expiry_alerts": result["expiry_alerts"],
        "stock_alerts": result["stock_alerts"],
        "summary": result["summary"],
        "validation_errors": result["validation_errors"]
    }


# ==================== TEST EXECUTION ====================
if __name__ == "__main__":
    # Test the agent with sample data
    result = run_inventory_agent("sample_inventory.xlsx")
    
    print("SUMMARY:")
    print(result["summary"]["executive_summary"])