# 📦 Inventory AI Agent

AI-powered inventory management system for FMCG companies using LangGraph + OpenAI GPT-4.

## 🚀 Features

- ⚠️ **Expiry Detection**: Alerts for products expiring within 30 days
- 📉 **Low Stock Alerts**: Automatic reorder recommendations
- 🤖 **AI Recommendations**: GPT-4 powered action suggestions
- 📧 **Email Notifications**: Automated Gmail alerts
- 📊 **Interactive Dashboard**: Streamlit-based UI

## 🛠️ Installation
```bash
# 1. Clone repository
git clone https://github.com/YOUR_USERNAME/inventory-ai-agent.git
cd inventory-ai-agent

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create .env file
# Add your OpenAI API key:
OPENAI_API_KEY=sk-your-key-here

# 4. Generate sample data
python 1_create_sample_data.py

# 5. Run the app
streamlit run 4_streamlit_app.py
```

## 📋 Excel Format Required

| Column | Description |
|--------|-------------|
| batch_id | Unique batch identifier |
| product_name | Product name |
| quantity | Total quantity |
| expiry_date | Format: YYYY-MM-DD |
| reorder_level | Minimum stock threshold |
| current_stock | Current inventory level |
| unit_price | Price per unit (₹) |

## 🔐 Setup Gmail (Optional)

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable Gmail API
3. Download OAuth credentials as `client_secret.json`
4. Place in project root (don't commit to GitHub!)

## 🎯 Tech Stack

- **LangGraph** - AI agent orchestration
- **OpenAI GPT-4** - Intelligent recommendations
- **Streamlit** - Web interface
- **Pandas** - Data processing
- **Gmail API** - Email alerts

## 📸 Screenshots

*(Add screenshots here after deployment)*

## 🚀 Deploy to Streamlit Cloud

1. Fork this repository
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub account
4. Select this repository
5. Add `OPENAI_API_KEY` in Secrets (Streamlit dashboard)
6. Deploy!

## ⚠️ Important Notes

- Never commit `.env`, `client_secret.json`, or `token.json`
- Use Streamlit Secrets for API keys in production
- Sample data is included for testing

## 📧 Contact

For questions or demo: [Your Email]

## 📄 License

MIT License
