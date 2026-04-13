# QueryFlow - AI-Powered SQL Analytics Chatbot

[![FastAPI](https://img.shields.io/badge/FastAPI-0.104.1-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?style=flat-square&logo=postgresql)](https://www.postgresql.org/)
[![Claude API](https://img.shields.io/badge/Claude-API-orange?style=flat-square)](https://www.anthropic.com/)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

##  Overview

QueryFlow is a **production-grade AI-powered SQL analytics chatbot** that translates natural language questions into SQL queries. Built with enterprise-scale data (250K+ customers, 2.6M+ transactions), it demonstrates end-to-end NLP→SQL pipeline architecture with real-world complexity.

**[ Live Demo](https://queryflow-production.up.railway.app/)**

---

##  Key Features

- **Natural Language to SQL**: Ask questions in plain English, get SQL-generated answers
- **LLM-Powered Intent Parsing**: Claude 3.5 understands context and user intent
- **Safe SQL Execution**: Validates queries before execution to prevent injection attacks
- **Real-Time Dashboard**: Interactive web interface with instant query results
- **Enterprise Data Scale**: 
  - 250,000 customers
  - 874,738 accounts
  - 2,600,000+ transactions
  - 18-table normalized schema
- **Production-Ready API**: OpenAPI 3.1 documentation, type-safe endpoints
- **Cloud Deployment**: Deployed on Railway with Railway PostgreSQL

---

##  Architecture

```
┌─────────────────┐
│   User Query    │ "Show me top 10 customers by lifetime value"
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  Intent Parser (Claude API)         │
│  • Understands semantic meaning     │
│  • Extracts entities & context      │
│  • Returns structured JSON intent   │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  SQL Generator (Claude API)         │
│  • Translates intent to SQL         │
│  • Schema-aware query generation    │
│  • Optimized for performance        │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  SQL Validator & Executor           │
│  • Validates syntax & safety        │
│  • Executes against PostgreSQL      │
│  • Returns typed results            │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────┐
│   Dashboard     │ Display results with query breakdown
│   Results       │
└─────────────────┘
```

---

## 🛠️ Tech Stack

### Backend
- **Framework**: FastAPI 0.104.1
- **Runtime**: Uvicorn (ASGI)
- **Database**: PostgreSQL 15 (Railway)
- **ORM/Query**: psycopg (native)
- **LLM**: Anthropic Claude 3.5 Sonnet
- **NLP Pipeline**: LangChain

### Frontend
- **HTML/CSS/JavaScript** (vanilla, no frameworks)
- **Visualization**: Plotly.js
- **Styling**: Dark theme (production-grade UI)

### Infrastructure
- **Deployment**: Railway
- **Database Hosting**: Railway PostgreSQL
- **API Documentation**: OpenAPI 3.1 / Swagger

### Data Layer
- **Schema**: 18 normalized tables
- **Data Volume**: 3.7M+ records
- **Indexes**: Query optimization with 15+ indexes

---

## 📊 Data Schema

### Core Tables
- **Customers** (250,000 records)
  - customer_id, first_name, last_name, email, phone
  - country, signup_date, kyc_status, is_active
  
- **Accounts** (874,738 records)
  - account_id, customer_id, account_type_id
  - balance, status, currency, opened_date
  
- **Transactions** (2,600,000+ records)
  - transaction_id, account_id, amount, category_id
  - transaction_date, transaction_time, status, merchant_name
  
- **Fraud Scores** (874,738 records)
  - fraud_score_id, account_id, fraud_score (0-100)
  - risk_level (Low/Medium/High/Critical), reasoning

### Supporting Tables
- Regions (4), Business Units (4), Branches (50)
- Account Types (5), Transaction Categories (8)
- Daily Account Balances (1.5M+), AML Alerts, Transaction Flags

---

## 🚀 API Endpoints

### Dashboard
```
GET /
├─ Returns interactive HTML dashboard
└─ Served with static CSS/JS assets
```

### Health Check
```
GET /health
├─ Returns: {"status": "healthy", "database": "connected", "version": "0.1.0"}
└─ Database connection validation
```

### Query Execution
```
POST /query
├─ Request:  {"question": "Show me top 10 customers by lifetime value"}
├─ Response: {
│     "original_question": "...",
│     "intent": "{parsed_intent_json}",
│     "sql_generated": "SELECT ...",
│     "results": [{...}, {...}],
│     "row_count": 10
│   }
└─ Full pipeline: NLP → SQL → Execution → Results
```

---

## 🔄 Query Pipeline Example

### Input
```
"Which accounts have the highest fraud scores?"
```

### Intent Parsing (Claude)
```json
{
  "intent": "retrieve_high_fraud_accounts",
  "filters": {"risk_level": "High"},
  "order": "fraud_score DESC",
  "limit": 10
}
```

### Generated SQL
```sql
SELECT 
  a.account_id,
  a.account_number,
  f.fraud_score,
  f.risk_level
FROM accounts a
JOIN fraud_scores f ON a.account_id = f.account_id
WHERE f.risk_level = 'High'
ORDER BY f.fraud_score DESC
LIMIT 10;
```

### Results
```json
{
  "results": [
    {
      "account_id": 42851,
      "account_number": "ES9121296290-5929",
      "fraud_score": 97,
      "risk_level": "Critical"
    },
    ...
  ],
  "row_count": 10
}
```

---

## 🏃 Quick Start

### Prerequisites
- Python 3.14+
- PostgreSQL 15+
- Anthropic API key

### Local Setup

1. **Clone Repository**
```bash
git clone https://github.com/Suvy853/QueryFlow.git
cd queryflow
```

2. **Create Virtual Environment**
```bash
python -m venv venv
source venv/Scripts/activate  # Windows
source venv/bin/activate      # macOS/Linux
```

3. **Install Dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure Environment**
```bash
# Create .env file
echo "DATABASE_URL=postgresql://user:password@localhost:5432/queryflow" > .env
echo "ANTHROPIC_API_KEY=sk-ant-..." >> .env
```

5. **Initialize Database**
```bash
python data/load_schema.py
python data/data_generator.py
```

6. **Start Server**
```bash
python -m backend.app
```

7. **Access Dashboard**
```
Open: http://localhost:8000/
```

---

## 📈 Performance Metrics

- **Query Execution**: < 2 seconds (average)
- **Intent Parsing**: ~500ms (Claude API)
- **Database Queries**: < 1000ms (with indexes)
- **Dashboard Load**: < 500ms
- **Data Volume**: 3.7M+ rows
- **Schema Complexity**: 18 tables, 50+ fields

---

## 🔐 Security Features

- ✅ **SQL Injection Prevention**: Query validation before execution
- ✅ **Input Sanitization**: Type-safe Pydantic models
- ✅ **Environment Secrets**: API keys in .env (never in code)
- ✅ **Database Constraints**: Foreign keys, unique constraints
- ✅ **Error Handling**: Safe error messages (no SQL exposure)

---

## 🎓 What This Project Demonstrates

### AI/ML Engineering
- ✅ LLM API integration (Anthropic Claude)
- ✅ Prompt engineering & intent parsing
- ✅ Multi-stage NLP pipeline
- ✅ Error handling & validation

### Backend Architecture
- ✅ FastAPI best practices
- ✅ Type-safe Python (Pydantic)
- ✅ Database connection pooling
- ✅ Clean separation of concerns

### Data Engineering
- ✅ Enterprise-scale schema design (18 tables)
- ✅ Normalized relational data (250K+ customers)
- ✅ Query optimization with indexes
- ✅ Data generation at scale (2.6M+ records)

### DevOps & Deployment
- ✅ Cloud deployment (Railway)
- ✅ Environment configuration
- ✅ Database migrations
- ✅ OpenAPI documentation

### Frontend
- ✅ Responsive web UI
- ✅ Real-time query results
- ✅ Data visualization (Plotly)
- ✅ Error handling & loading states

---

## Project Structure

```
queryflow/
├── backend/
│   ├── app.py                 # FastAPI app, routes
│   ├── intent_parser.py       # NLP intent extraction
│   ├── sql_generator.py       # SQL generation logic
│   └── sql_executor.py        # Safe query execution
├── frontend/
│   └── index.html             # Dashboard UI
├── static/
│   ├── dashboard.js           # Frontend logic
│   └── style.css              # Styling
├── data/
│   ├── schema.sql             # 18-table schema
│   ├── load_schema.py         # Schema loader
│   └── data_generator.py      # 3.7M row generator
├── requirements.txt           # Dependencies
├── .env                       # Secrets (git ignored)
├── .gitignore                 # Git ignore rules
├── Procfile                   # Railway deployment
└── README.md                  # This file
```

---

##  Testing Queries

Try these queries on the live dashboard:

```
1. "Show me top 10 customers by lifetime value"
2. "Which accounts have the highest fraud scores?"
3. "What is the total transaction volume by country?"
4. "List customers from the United States with verified KYC status"
5. "Show me accounts with a balance over 500,000"
6. "How many active accounts are in each region?"
7. "What are the most common transaction categories?"
8. "Show me customers who signed up in 2023"
```

---

## 🔮 Future Enhancements

- [ ] **Multi-table JOINs**: More complex query generation
- [ ] **Query Caching**: Cache frequent queries
- [ ] **Real-time Updates**: WebSocket support for live dashboards
- [ ] **Export Features**: CSV/JSON/Excel downloads
- [ ] **Query Analytics**: Log & analyze common queries
- [ ] **Advanced Filtering**: Date ranges, aggregations
- [ ] **Audit Logging**: Track all queries & results
- [ ] **Role-Based Access**: Different user permissions

---

## Key Technical Decisions

### Why FastAPI?
- Type safety with Pydantic
- Automatic OpenAPI docs
- Async-ready for scale
- Production-grade performance

### Why PostgreSQL?
- ACID compliance for financial data
- Advanced query optimization
- JSON support for complex data
- 18-table normalized schema scales efficiently

### Why Claude API?
- Superior NLP understanding
- Handles complex intent parsing
- SQL generation with semantic awareness
- Cost-effective for production workloads

### Why Railway?
- Frictionless deployment
- Built-in PostgreSQL
- Environment management
- Scale-ready infrastructure

---

## 📝 License

MIT License - see LICENSE file for details

---

## 👨‍💻 Author

**Suveera** - Master's in Analytics, Northeastern University (June 2026)
- AI Engineer | Data Engineer | Full-Stack Builder
- Specializing in LLM integration & production AI systems

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Commit changes
4. Push to branch
5. Open a Pull Request

---

## 📞 Contact & Links

- **GitHub**: [Suvy853/QueryFlow](https://github.com/Suvy853/QueryFlow)
- **Live Demo**: [QueryFlow Dashboard](https://queryflow-production.up.railway.app/)
- **Portfolio**: [View other projects](https://github.com/Suvy853)

---

## 📋 Acknowledgments

- Anthropic Claude API for NLP capabilities
- Railway for seamless deployment
- PostgreSQL for enterprise-grade data management
- FastAPI community for best practices

---

**⭐ If you find this project useful, please star it on GitHub!**

**Built with ❤️ for AI Engineer roles at JPMorgan Chase, KPMG, BCG, and ADP**