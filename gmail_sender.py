"""
Gmail API integration for sending inventory alert emails
Uses client_secret.json for OAuth authentication
"""

import os
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.send']


def get_gmail_service():
    """
    Authenticate and return Gmail API service
    Uses client_secret.json (your existing file)
    """
    creds = None
    
    # Check if we have saved credentials
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    # If no valid credentials, authenticate
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # Use your client_secret.json file
            flow = InstalledAppFlow.from_client_secrets_file(
                'client_secret.json', SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next time
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)


def create_alert_email_html(alerts_data: dict, recipient: str) -> MIMEMultipart:
    """
    Create beautifully formatted HTML email with alerts
    """
    message = MIMEMultipart('alternative')
    message['To'] = recipient
    message['Subject'] = f"🚨 Inventory Alert: {alerts_data['summary']['total_alerts']} Issues Detected"
    
    # Build HTML email body
    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                       color: white; padding: 20px; text-align: center; }}
            .summary-box {{ background: #fff3e0; padding: 15px; border-left: 4px solid #ff9800; 
                           margin: 20px 0; border-radius: 5px; }}
            table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
            th {{ background: #f5f5f5; padding: 12px; text-align: left; border: 1px solid #ddd; 
                  font-weight: bold; }}
            td {{ padding: 12px; border: 1px solid #ddd; }}
            .priority-high {{ color: #d32f2f; font-weight: bold; }}
            .priority-medium {{ color: #ff9800; font-weight: bold; }}
            .section-title {{ color: #1976d2; margin-top: 30px; border-bottom: 2px solid #1976d2; 
                             padding-bottom: 10px; }}
            .footer {{ margin-top: 30px; padding: 15px; background: #e8f5e9; 
                      border-left: 4px solid #4caf50; border-radius: 5px; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>📦 Inventory Alert Report</h1>
            <p>AI-Powered Inventory Management System</p>
        </div>
        
        <div style="padding: 20px;">
            <div class="summary-box">
                <strong>📊 Executive Summary</strong><br><br>
                {alerts_data['summary']['executive_summary']}
            </div>
    """
    
    # Expiry Alerts Section
    if alerts_data['expiry_alerts']:
        html_body += f"""
            <h2 class="section-title">⚠️ Expiry Alerts ({len(alerts_data['expiry_alerts'])})</h2>
            <table>
                <tr>
                    <th>Priority</th>
                    <th>Product</th>
                    <th>Batch ID</th>
                    <th>Quantity</th>
                    <th>Days Left</th>
                    <th>Value at Risk</th>
                    <th>Recommended Action</th>
                </tr>
        """
        
        for alert in alerts_data['expiry_alerts']:
            priority_class = "priority-high" if alert['priority'] == "HIGH" else "priority-medium"
            html_body += f"""
                <tr>
                    <td class="{priority_class}">{alert['priority']}</td>
                    <td><strong>{alert['product']}</strong></td>
                    <td>{alert['batch_id']}</td>
                    <td>{alert['quantity']:,} units</td>
                    <td>{alert['days_left']} days</td>
                    <td>₹{alert['value']:,.0f}</td>
                    <td>{alert['action']}</td>
                </tr>
            """
        
        html_body += """
            </table>
        """
    
    # Stock Alerts Section
    if alerts_data['stock_alerts']:
        html_body += f"""
            <h2 class="section-title">📉 Stock Alerts ({len(alerts_data['stock_alerts'])})</h2>
            <table>
                <tr>
                    <th>Priority</th>
                    <th>Product</th>
                    <th>Current Stock</th>
                    <th>Reorder Level</th>
                    <th>Shortage</th>
                    <th>Recommended Action</th>
                </tr>
        """
        
        for alert in alerts_data['stock_alerts']:
            priority_class = "priority-high" if alert['priority'] == "HIGH" else "priority-medium"
            html_body += f"""
                <tr>
                    <td class="{priority_class}">{alert['priority']}</td>
                    <td><strong>{alert['product']}</strong></td>
                    <td>{alert['current_stock']:,} units</td>
                    <td>{alert['reorder_level']:,} units</td>
                    <td>{alert['shortage']:,} units</td>
                    <td>{alert['action']}</td>
                </tr>
            """
        
        html_body += """
            </table>
        """
    
    # Footer with stats
    html_body += f"""
            <div class="footer">
                <strong>📈 Summary Statistics</strong><br><br>
                • <strong>Total Value at Risk:</strong> ₹{alerts_data['summary']['value_at_risk']:,.0f}<br>
                • <strong>High Priority Items:</strong> {alerts_data['summary']['high_priority_count']}<br>
                • <strong>Report Generated:</strong> {alerts_data['summary']['generated_at']}<br>
            </div>
            
            <p style="color: #666; margin-top: 30px; text-align: center; font-size: 12px;">
                <em>This is an automated alert from your Inventory AI Agent<br>
                Powered by LangGraph + OpenAI GPT-4</em>
            </p>
        </div>
    </body>
    </html>
    """
    
    message.attach(MIMEText(html_body, 'html'))
    return message


def send_inventory_alert(alerts_data: dict, recipient_email: str) -> tuple[bool, str]:
    """
    Send inventory alert email via Gmail API
    
    Args:
        alerts_data: Dictionary with expiry_alerts, stock_alerts, summary
        recipient_email: Email address to send to
        
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        # Get Gmail service
        service = get_gmail_service()
        
        # Create email message
        message = create_alert_email_html(alerts_data, recipient_email)
        
        # Encode and send
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        send_result = service.users().messages().send(
            userId='me',
            body={'raw': raw_message}
        ).execute()
        
        return True, f"Email sent successfully to {recipient_email} (ID: {send_result['id']})"
        
    except FileNotFoundError:
        return False, "Error: client_secret.json not found. Please add your Gmail OAuth credentials."
    
    except Exception as e:
        return False, f"Failed to send email: {str(e)}"


# ==================== TEST FUNCTION ====================
def test_email_sending():
    """
    Test email sending with dummy data
    Run this once to authenticate: python 3_gmail_sender.py
    """
    print("🧪 Testing email functionality...\n")
    
    # Dummy alert data
    test_data = {
        "expiry_alerts": [
            {
                "priority": "HIGH",
                "product": "Jeera Powder",
                "batch_id": "B001",
                "quantity": 5000,
                "days_left": 12,
                "value": 125000,
                "action": "Run 25% discount promotion immediately"
            },
            {
                "priority": "MEDIUM",
                "product": "Red Chili Powder",
                "batch_id": "B004",
                "quantity": 4500,
                "days_left": 25,
                "value": 130500,
                "action": "Bundle with other products at 15% off"
            }
        ],
        "stock_alerts": [
            {
                "priority": "HIGH",
                "product": "Turmeric Powder",
                "current_stock": 200,
                "reorder_level": 800,
                "shortage": 600,
                "action": "Reorder 1000 units within 3 days"
            }
        ],
        "summary": {
            "total_alerts": 3,
            "expiry_count": 2,
            "stock_count": 1,
            "value_at_risk": 255500,
            "high_priority_count": 2,
            "executive_summary": "Critical: 2 products expiring soon with ₹2.55L at risk. Immediate action required on high-priority items.",
            "generated_at": "2025-10-29T10:30:00"
        }
    }
    
    # Get recipient email
    test_email = input("Enter your email to send test alert: ").strip()
    
    if not test_email:
        print("❌ No email provided. Test cancelled.")
        return
    
    print(f"\n📧 Sending test email to {test_email}...")
    success, message = send_inventory_alert(test_data, test_email)
    
    if success:
        print(f"✅ {message}")
        print("\n💡 Check your inbox! token.json has been created for future use.")
    else:
        print(f"❌ {message}")


if __name__ == "__main__":
    test_email_sending()