# Power BI Deployment Quick Reference

## 🚀 TL;DR: Deploy in 3 Steps

### Step 1: Database (15 min)
```sql
-- Open SQL Server Management Studio (SSMS)
-- Open: SQL_Server_Schema.sql
-- Execute (F5)
```

### Step 2: Migrate Data (10 min)
```bash
cd d:\code\SurveyApp

# Update connection string in migrate_to_sql_server.py
# Then run:
python migrate_to_sql_server.py
```

### Step 3: Power BI (30 min)
```
Power BI Desktop:
  Home → Get Data → SQL Server
    Server: YOUR_SERVER_NAME
    Database: survey_db
    Import: Fact_SurveyResponses, Fact_SurveyAnswers,
            Dim_Questions, Dim_Date, Dim_Geography
    
  Create relationships:
    Fact_SurveyResponses → Dim_Date (on DateKey)
    Fact_SurveyResponses → Dim_Geography (on Country)
    
  Build report (copy template below)
  
  Publish to Power BI Service
```

**Total Time: ~1 hour**

---

## 🔧 Connection Strings

### SQL Server (Production)
```
Server=YOUR_SERVER_NAME;
Database=survey_db;
Integrated Security=true;
```

### Connection String for Python
```python
DATABASE_URL = "mssql+pyodbc:///?odbc_connect=Driver={ODBC Driver 17 for SQL Server};Server=YOUR_SERVER_NAME;Database=survey_db;Trusted_Connection=yes"
```

---

## 📊 Copy-Paste Report Templates

### Template 1: Dashboard (5 visuals)

Add these visuals to your report:

**1. Total Responses (Card)**
```
Data: Fact_SurveyResponses → ResponseID
Aggregation: Count
```

**2. Responses by Date (Line Chart)**
```
Axis: Dim_Date → Date (Date hierarchy not set)
Values: Count of ResponseID
Filter: Last 90 days
```

**3. Geographic Distribution (Map)**
```
Location: Dim_Geography → CountryName
Size: Count of ResponseID
```

**4. Top Answers (Clustered Bar)**
```
Axis: Fact_SurveyAnswers → AnswerText (Top 10)
Values: Count of AnswerID
Sort: Descending
```

**5. Completion Rate (Gauge)**
```
Value: Count(ResponseID where IsValid=TRUE) / Count(ResponseID)
Target: 100%
Minimum: 0%
```

---

## 💾 Key SQL Queries

### Recent Responses
```sql
SELECT TOP 10
    ResponseID, UserSignature, SubmittedDateTime, Country
FROM Fact_SurveyResponses
ORDER BY SubmittedDateTime DESC;
```

### Answer Distribution
```sql
SELECT 
    QuestionID, AnswerText, COUNT(*) as Count
FROM Fact_SurveyAnswers
GROUP BY QuestionID, AnswerText
ORDER BY Count DESC;
```

### Geographic Breakdown
```sql
SELECT 
    g.CountryName, COUNT(DISTINCT r.ResponseID) as Responses
FROM Fact_SurveyResponses r
LEFT JOIN Dim_Geography g ON r.Country = g.CountryCode
GROUP BY g.CountryName
ORDER BY Responses DESC;
```

---

## ⚡ Troubleshooting (30 sec fixes)

| Problem | Quick Fix |
|---------|-----------|
| Can't connect SQL Server | Check firewall (port 1433 open) |
| Power BI slow | Use aggregate tables instead of fact tables |
| Data not refreshing | Run: `EXEC sp_UpdateAnalytics;` |
| Missing data | Run: `SELECT COUNT(*) FROM Fact_SurveyAnswers;` |
| Wrong values in report | Check relationships are correct |

---

## 📋 Pre-Flight Checklist

- [ ] SQL Server 2019+ installed
- [ ] Database `survey_db` created
- [ ] Schema script executed
- [ ] Migration script run successfully
- [ ] Connection string tested
- [ ] FastAPI restarted
- [ ] Power BI Desktop installed
- [ ] Can connect to SQL Server from Power BI

---

## 🎯 Success Indicators

✅ **You're ready** when:
- SQL Server has data
- Power BI shows correct row counts
- Reports display without errors
- Refresh completes automatically
- No connection warnings

---

## 📞 Critical Links

- SQL_Server_Schema.sql — Run first
- migrate_to_sql_server.py — Run second
- SQL_SERVER_POWERBI_GUIDE.md — Detailed guide
- POWERBI_DEPLOYMENT_CHECKLIST.md — Full checklist

---

**Estimated Setup Time: 1-2 hours**  
**Required Expertise: Basic SQL + Power BI**  
**Support: See POWERBI_DEPLOYMENT_CHECKLIST.md**
