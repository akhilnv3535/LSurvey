# SQL Server + Power BI Integration Guide

## 📊 Database Architecture for Analytics

### Why This Structure?

The SQL Server schema is optimized for **Power BI analytics** with:
- ✅ **Star Schema** - Perfect for Power BI data models
- ✅ **Fact Tables** - Store transactional survey data
- ✅ **Dimension Tables** - Store reference data (questions, options, dates, geography)
- ✅ **Aggregate Tables** - Pre-calculated summaries for performance
- ✅ **Views** - Simplified layers for Power BI connections

---

## 🗄️ Database Structure Overview

```
┌─────────────────────────────────────────────────────┐
│            FACT TABLES (Transactional)              │
├─────────────────────────────────────────────────────┤
│ Fact_SurveyResponses                                │
│  • ResponseID (PK)                                  │
│  • UserSignature (Unique)                           │
│  • SubmittedDate, SubmittedTime                     │
│  • IP, UserAgent, BrowserType                       │
│  • Country, Region, Timezone                        │
│  • IsValid, IsAdminFlagged                          │
│                                                     │
│ Fact_SurveyAnswers                                  │
│  • AnswerID (PK)                                    │
│  • ResponseID (FK)                                  │
│  • QuestionID, AnswerText                           │
│  • AnswerType, AnswerValueNumeric                   │
└─────────────────────────────────────────────────────┘
         │                         │
         ↓                         ↓
┌──────────────────┐    ┌─────────────────────┐
│ DIMENSIONS       │    │ AGGREGATES          │
├──────────────────┤    ├─────────────────────┤
│ Dim_Questions    │    │ Agg_DailyResponse   │
│ Dim_QuestionText │    │ Agg_QuestionAnalytics
│ Dim_AnswerOptions│    └─────────────────────┘
│ Dim_Date         │
│ Dim_Timezone     │
│ Dim_Geography    │
└──────────────────┘
         │
         ↓
    VIEWS (for Power BI)
    • V_SurveyResponses
    • V_SurveyAnswersDetail
    • V_ResponseCompletion
```

---

## 🚀 Migration from SQLite to SQL Server

### Step 1: Export SQLite Data

```python
import sqlite3
import pyodbc
from datetime import datetime

# Connect to SQLite
sqlite_conn = sqlite3.connect('survey.db')
sqlite_cursor = sqlite_conn.cursor()

# Get all responses and answers
sqlite_cursor.execute('SELECT * FROM responses')
responses = sqlite_cursor.fetchall()

sqlite_cursor.execute('SELECT * FROM answers')
answers = sqlite_cursor.fetchall()

print(f"Responses: {len(responses)}")
print(f"Answers: {len(answers)}")

sqlite_conn.close()
```

### Step 2: Create SQL Server Connection String

```python
# For FastAPI app.py
DATABASE_URL = "mssql+pyodbc://username:password@server:1433/survey_db?driver=ODBC+Driver+17+for+SQL+Server"

# Or using Windows Authentication
DATABASE_URL = "mssql+pyodbc://trusted_connection=yes;database=survey_db;server=SERVER_NAME?driver=ODBC+Driver+17+for+SQL+Server"
```

### Step 3: Update Python Schema

```python
# app.py - Updated for SQL Server

from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql.expression import text

# SQL Server supports larger VARCHAR
class Response(Base):
    __tablename__ = "fact_survey_responses"
    
    id = Column(Integer, primary_key=True)
    user_signature = Column(String(64), unique=True, nullable=False, index=True)
    submitted_at = Column(DateTime, nullable=False, index=True)
    ip_address = Column(String(45))
    user_agent = Column(String(512))
    browser_type = Column(String(50))
    device_type = Column(String(50))
    country = Column(String(2))
    timezone_id = Column(String(50))
    is_valid = Column(Boolean, default=True)
    is_admin_flagged = Column(Boolean, default=False)
    admin_notes = Column(String(1000))
```

### Step 4: Run Migration Script

```sql
-- In SQL Server Management Studio
-- Step 1: Create all tables (run SQL_Server_Schema.sql)
-- Step 2: Import data from staging area
-- Step 3: Verify data integrity
-- Step 4: Update statistics and indexes

EXEC sp_UpdateStats;
```

---

## 📈 Power BI Connection Setup

### Option 1: Direct SQL Server Connection

```
1. Open Power BI Desktop
2. Click "Get Data" → "SQL Server"
3. Server: your-sql-server.database.windows.net
4. Database: survey_db
5. Import mode: Direct Query or Import
6. Select tables/views
```

### Option 2: Use Views Only (Recommended)

```
1. In Power BI: Get Data → SQL Server
2. Select only the V_ views:
   • V_SurveyResponses
   • V_SurveyAnswersDetail
   • V_ResponseCompletion
3. This provides optimized data access
```

### Option 3: Use Power BI Dataflows

```json
{
  "source": {
    "type": "SQL",
    "server": "your-server",
    "database": "survey_db",
    "query": "SELECT * FROM V_SurveyResponses"
  },
  "transformations": [
    {"type": "rename", "old": "SubmittedDateTime", "new": "Date"},
    {"type": "format", "column": "Date", "format": "date"}
  ]
}
```

---

## 🎯 Best Practices for Power BI

### 1. **Star Schema Design**
✓ Fact tables store numbers (counts, values)
✓ Dimension tables store attributes (names, descriptions)
✓ Use foreign keys to join them
✓ Reduces data duplication by 70-80%

### 2. **Indexing Strategy**

```sql
-- Create indexes for frequently filtered columns
CREATE INDEX IDX_SubmittedDate 
    ON Fact_SurveyResponses(SubmittedDate) 
    WHERE IsValid = 1;

CREATE INDEX IDX_Country 
    ON Fact_SurveyResponses(Country);

-- Columnstore index for analytics
CREATE CLUSTERED COLUMNSTORE INDEX IDX_Answers_ColumnStore
    ON Fact_SurveyAnswers;
```

### 3. **Aggregate Tables for Performance**

```sql
-- Create pre-aggregated tables
CREATE TABLE Agg_ResponsesByCountry (
    Country VARCHAR(2),
    QuestionID VARCHAR(10),
    AnswerText NVARCHAR(500),
    ResponseCount INT,
    LastUpdated DATETIME2
);

-- Refresh daily
EXEC sp_UpdateAnalytics;
```

### 4. **Row-Level Security**

```sql
-- If multiple organizations use the survey
CREATE TABLE Org_ResponseAccess (
    OrgID INT,
    UserEmail VARCHAR(100),
    CanViewAllCountries BIT
);

-- In Power BI: Add role-based filters
```

---

## 📊 Power BI Report Examples

### Report 1: Response Overview

**Visualizations:**
- Card: Total Responses
- Card: Average Completion Rate
- Line Chart: Responses Over Time
- Map: Geographic Distribution
- Gauge: Completion %

**DAX Measure:**
```dax
Total_Responses = COUNTA(Fact_SurveyResponses[ResponseID])

Valid_Responses = CALCULATE(
    COUNTA(Fact_SurveyResponses[ResponseID]),
    Fact_SurveyResponses[IsValid] = TRUE()
)

Completion_Rate = DIVIDE(
    COUNTA(Fact_SurveyResponses[ResponseID]),
    TOTALDAY(Fact_SurveyResponses[ResponseID]) * 100
)
```

### Report 2: Question Analytics

**Visualizations:**
- Clustered Bar: Answer Distribution by Question
- 100% Stacked Bar: Multi-select Answer Comparison
- Pie: Most Common Answers
- Ribbon Chart: Top Answers Over Time

**DAX:**
```dax
Answer_Count = COUNTA(Fact_SurveyAnswers[AnswerID])

Answer_Percentage = DIVIDE(
    COUNTA(Fact_SurveyAnswers[AnswerID]),
    CALCULATE(
        COUNTA(Fact_SurveyAnswers[AnswerID]),
        ALL(Fact_SurveyAnswers[AnswerText])
    ) * 100
)

Most_Common = TOPN(
    1,
    VALUES(Fact_SurveyAnswers[AnswerText]),
    [Answer_Count]
)
```

### Report 3: Demographics & Trends

**Visualizations:**
- Map: Responses by Country
- Line: Trends by Month
- Scatter: Device Type vs Browser Distribution
- Table: Responder Details

**Relationships:**
- Fact_SurveyResponses → Dim_Geography (Country)
- Fact_SurveyResponses → Dim_Date (SubmittedDate)
- Fact_SurveyAnswers → Dim_Questions (QuestionID)

---

## 🔄 Data Refresh Strategy

### Automatic Refresh (Recommended)

```sql
-- SQL Server Agent Job
-- Refresh every day at 2 AM

BEGIN
    -- Step 1: Update aggregates
    EXEC sp_UpdateAnalytics;
    
    -- Step 2: Rebuild statistics
    EXEC sp_UpdateStats;
    
    -- Step 3: Archive old data
    EXEC sp_ArchiveOldResponses @DaysToKeep = 730;
END;
```

### Power BI Refresh

```
Power BI Service Settings:
├─ Refresh frequency: Every day at 3 AM
├─ Retry: 2 times
├─ Notification: Email on failure
└─ Performance analyzer enabled
```

---

## 🔐 Security & Access Control

### Database Level

```sql
-- Create Power BI service principal role
CREATE USER [PowerBI_Service] FROM LOGIN [PowerBI_Service]
ALTER ROLE db_reader ADD MEMBER [PowerBI_Service]

-- Grant execute on stored procedures
GRANT EXECUTE ON sp_UpdateAnalytics TO [PowerBI_Reader]
```

### Power BI Level

```
1. Publish to Power BI Service
2. Configure row-level security if multi-tenant
3. Set up app workspace for sharing
4. Enable refresh diagnostics
5. Monitor usage via Power BI Admin Portal
```

---

## 📊 Sample Power BI Queries

### Q1: Get Survey Response Trends

```sql
SELECT 
    CAST(SubmittedDateTime AS DATE) as Date,
    COUNT(*) as TotalResponses,
    COUNT(DISTINCT UserSignature) as UniqueUsers,
    COUNT(CASE WHEN IsValid=1 THEN 1 END) as ValidResponses
FROM Fact_SurveyResponses
GROUP BY CAST(SubmittedDateTime AS DATE)
ORDER BY Date DESC;
```

### Q2: Get Top 5 Answers per Question

```sql
WITH RankedAnswers AS (
    SELECT 
        QuestionID,
        AnswerText,
        COUNT(*) as AnswerCount,
        ROW_NUMBER() OVER (PARTITION BY QuestionID ORDER BY COUNT(*) DESC) as Rank
    FROM Fact_SurveyAnswers
    WHERE LanguageCode = 'en'
    GROUP BY QuestionID, AnswerText
)
SELECT * FROM RankedAnswers WHERE Rank <= 5;
```

### Q3: Geographic Analysis

```sql
SELECT 
    g.CountryName,
    g.Region,
    COUNT(DISTINCT r.ResponseID) as TotalResponses,
    COUNT(DISTINCT r.UserSignature) as UniqueUsers,
    ROUND(AVG(CAST(a.AnswerValueNumeric AS FLOAT)), 2) as AvgRating
FROM Fact_SurveyResponses r
LEFT JOIN Fact_SurveyAnswers a ON r.ResponseID = a.ResponseID
LEFT JOIN Dim_Geography g ON r.Country = g.CountryCode
GROUP BY g.CountryName, g.Region
ORDER BY TotalResponses DESC;
```

---

## 🎛️ Performance Tuning

### Query Optimization

```sql
-- Add column statistics
UPDATE STATISTICS Fact_SurveyResponses;
UPDATE STATISTICS Fact_SurveyAnswers;

-- Check execution plans
SET STATISTICS IO ON;

-- Use appropriate indexes
CREATE NONCLUSTERED INDEX IDX_Answers_Question
    ON Fact_SurveyAnswers(QuestionID, LanguageCode)
    INCLUDE (AnswerText, AnswerValueNumeric);
```

### Partition Large Tables

```sql
-- If responses exceed 50 million rows
CREATE PARTITION FUNCTION PF_YearMonth (INT)
AS RANGE LEFT FOR VALUES (202401, 202402, ...);

CREATE PARTITION SCHEME PS_YearMonth
AS PARTITION PF_YearMonth TO (FG_2024_01, FG_2024_02, ...);

-- Move table to partitioned filegroup
ALTER TABLE Fact_SurveyAnswers
    ON PS_YearMonth(YEAR(CreatedDate)*100+MONTH(CreatedDate));
```

---

## 📋 Migration Checklist

- [ ] SQL Server instance created
- [ ] Database created with proper collation
- [ ] Schema tables created (run SQL script)
- [ ] Dimensions populated (questions, options, dates)
- [ ] Data migrated from SQLite
- [ ] Indexes created and rebuilt
- [ ] Statistics updated
- [ ] Aggregate tables populated
- [ ] Views tested
- [ ] Power BI dataset connected
- [ ] Sample reports created
- [ ] Row-level security configured (if needed)
- [ ] Refresh schedule configured
- [ ] Backup strategy implemented
- [ ] Performance baseline established

---

## 🚨 Troubleshooting

### Issue: Power BI Connection Fails

```
Solution:
1. Check firewall rules
2. Verify SQL Server is accessible
3. Test connection string in SSMS
4. Check SQL Server service is running
5. Verify credentials
```

### Issue: Slow Power BI Reports

```
Solution:
1. Enable query folding in Power Query
2. Use aggregated tables instead of fact tables
3. Apply filters to reduce data volume
4. Use column store indexes
5. Archive old data
```

### Issue: Data Not Updating

```
Solution:
1. Check SQL Server Agent jobs
2. Verify Power BI refresh schedule
3. Check for locked tables
4. Review error logs
5. Manually run sp_UpdateAnalytics
```

---

## 📚 Additional Resources

- [Microsoft: Star Schema Design](https://docs.microsoft.com/en-us/power-bi/guidance/star-schema)
- [SQL Server Best Practices](https://docs.microsoft.com/en-us/sql/relational-databases/best-practices)
- [Power BI Performance Guide](https://docs.microsoft.com/en-us/power-bi/guidance/power-bi-performance)
- [DAX Function Reference](https://dax.guide/)

---

**Created:** March 24, 2026  
**Version:** 1.0  
**Status:** Production Ready
