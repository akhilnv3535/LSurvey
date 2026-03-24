# Power BI Deployment Checklist

## Phase 1: Database Preparation ✓

### 1. SQL Server Setup
- [ ] SQL Server 2019 or later installed
- [ ] DATABASE created (survey_db)
- [ ] Collation set to UTF-8 compatible (SQL_Latin1_General_CP1_CI_AS)
- [ ] Network access configured (firewall rules, SQL Server port 1433 open)

### 2. Run Schema Script
```bash
# In SQL Server Management Studio (SSMS)
# Open: SQL_Server_Schema.sql
# Execute all statements
```

- [ ] All tables created
- [ ] All views created
- [ ] All stored procedures created
- [ ] All indexes created
- [ ] PowerBI_Reader role created

### 3. Verify Tables
```sql
SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES 
WHERE TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;
```

Expected tables:
- [ ] Fact_SurveyResponses
- [ ] Fact_SurveyAnswers
- [ ] Dim_Questions
- [ ] Dim_QuestionText
- [ ] Dim_AnswerOptions
- [ ] Dim_Date
- [ ] Dim_Timezone
- [ ] Dim_Geography
- [ ] Agg_DailyResponseSummary
- [ ] Agg_QuestionAnalytics
- [ ] Audit_Changes

---

## Phase 2: Data Migration ✓

### 4. Prepare Migration Script
```bash
cd d:\code\SurveyApp

# Edit migrate_to_sql_server.py
# Update SQL_SERVER_CONNECTION string with your credentials
```

- [ ] Connection string configured
- [ ] SQL Server credentials verified
- [ ] SQLite database (survey.db) available
- [ ] Required packages installed:
  ```bash
  pip install pyodbc
  ```

### 5. Run Migration
```bash
python migrate_to_sql_server.py
```

- [ ] Migration completed without errors
- [ ] Line "✓ Migration verified successfully!" appeared
- [ ] Record counts match between SQLite and SQL Server

### 6. Verify Migrated Data
```sql
-- Check response counts
SELECT COUNT(*) as ResponseCount FROM Fact_SurveyResponses;

-- Check answer counts
SELECT COUNT(*) as AnswerCount FROM Fact_SurveyAnswers;

-- Verify dimensional data
SELECT COUNT(*) as QuestionCount FROM Dim_Questions;
SELECT COUNT(*) as DateCount FROM Dim_Date;
SELECT COUNT(*) as CountryCount FROM Dim_Geography;
```

- [ ] All counts reasonable
- [ ] Sample data looks correct
- [ ] No NULL values in critical fields

---

## Phase 3: Backend Configuration ✓

### 7. Update app.py Database Connection
```python
# In app.py, find DATABASE_URL

# Change from SQLite:
# DATABASE_URL = "sqlite:///./survey.db"

# To SQL Server:
DATABASE_URL = "mssql+pyodbc://username:password@SERVER_NAME:1433/survey_db?driver=ODBC+Driver+17+for+SQL+Server"

# Or Windows Authentication:
DATABASE_URL = "mssql+pyodbc:///?odbc_connect=Driver={ODBC Driver 17 for SQL Server};Server=SERVER_NAME;Database=survey_db;Trusted_Connection=yes"
```

- [ ] DATABASE_URL updated
- [ ] Server name correct
- [ ] Credentials tested
- [ ] ODBC driver 17 installed on server

### 8. Install SQL Server Dependencies
```bash
pip install pyodbc
```

- [ ] pyodbc installed
- [ ] ODBC Driver 17 for SQL Server available on system

### 9. Restart FastAPI Server
```bash
# Stop existing server

# Restart:
uvicorn app:app --reload
```

- [ ] Server starts without errors
- [ ] Database connection successful
- [ ] /health endpoint responds

---

## Phase 4: Power BI Desktop Setup ✓

### 10. Install Power BI Desktop
- [ ] Download from Microsoft
- [ ] Install latest version
- [ ] Launch and login with your account

### 11. Create New Power BI Project
```
File → New
```

- [ ] New blank report created

### 12. Connect to SQL Server
```
Home → Get Data → SQL Server
  Server: your-server-name
  Database: survey_db
```

- [ ] Server accessible
- [ ] Authentication successful
- [ ] Database visible

### 13. Select Tables/Views
Choose Import (recommended for performance):
- [ ] Fact_SurveyResponses
- [ ] Fact_SurveyAnswers
- [ ] Dim_Questions
- [ ] Dim_Date
- [ ] Dim_Geography

Or alternatively, select Views only:
- [ ] V_SurveyResponses
- [ ] V_SurveyAnswersDetail
- [ ] V_ResponseCompletion

- [ ] Data loaded successfully
- [ ] Row counts visible
- [ ] No connection errors

### 14. Create Data Model
In Power BI:

```
Model view → Manage relationships
```

Create relationships:
- [ ] Fact_SurveyResponses → Dim_Date (on DateKey)
- [ ] Fact_SurveyResponses → Dim_Geography (on Country)
- [ ] Fact_SurveyAnswers → Fact_SurveyResponses (on ResponseID)
- [ ] Fact_SurveyAnswers → Dim_Questions (on QuestionID)

---

## Phase 5: Create Reports ✓

### 15. Create Report 1: Response Overview

**Homepage Dashboard:**

1. **Total Responses Card**
   - Field: Fact_SurveyResponses → ResponseID
   - Aggregation: Count
   - Format: Number with thousands separator

2. **Valid Responses Card**
   - Field: Fact_SurveyResponses → IsValid
   - Filter: IsValid = TRUE
   - Aggregation: Count Distinct ResponseID

3. **Unique Users Card**
   - Field: Fact_SurveyResponses → UserSignature
   - Aggregation: Count Distinct

4. **Completion Rate Gauge**
   - Value: Valid Responses / Total Responses
   - Target: 100%

5. **Responses Over Time (Line Chart)**
   - X-axis: Dim_Date → Date
   - Y-axis: Count of Responses
   - Filter: Last 90 days

6. **Geographic Distribution (Map)**
   - Location: Dim_Geography → CountryName
   - Size: Count of Responses

- [ ] Report 1 created
- [ ] All visualizations working
- [ ] Filters respond correctly

### 16. Create Report 2: Question Analytics

**Questions Dashboard:**

1. **Question Distribution (Clustered Bar)**
   - Axis: Dim_Questions → QuestionID
   - Value: Count of Answers
   - Sort: Descending

2. **Top 10 Answers (Table)**
   - Columns: QuestionID, AnswerText, Count
   - Rows: Top 10 by count
   - Format: Professional

3. **Answer Trends (Area Chart)**
   - Axis: Dim_Date → Date
   - Values: Multiple answer values stacked
   - Filter: Single question (dropdown)

4. **Answer Distribution by Question (Pie Charts)**
   - One pie per question type
   - Slices: Different answers
   - Values: Percentage

- [ ] Report 2 created
- [ ] Interactions enabled
- [ ] Navigation configured

### 17. Create Report 3: Detailed Analysis

**Analysis Dashboard:**

1. **Response Details (Table)**
   - ShowingUser: Fact_SurveyResponses columns
   - ResponseID, SubmittedDate, Country, IsValid
   - Sorting: By date descending
   - Pagination: Top 1000 rows

2. **Country Breakdown (Matrix)**
   - Rows: Dim_Geography → CountryName
   - Columns: Dim_Questions → QuestionID
   - Values: Sum of ResponseCount

3. **Device Analysis (Pie)**
   - Slices: DeviceType
   - Values: Count of Responses

4. **Response Timeline (Line)**
   - X: Dim_Date → Date
   - Y: Cumulative count of Responses

- [ ] Report 3 created
- [ ] All drill-through enabled
- [ ] Bookmarks configured

---

## Phase 6: Power BI Service Upload ✓

### 18. Publish to Power BI Service

```
File → Publish
```

- [ ] Select workspace
- [ ] Review dataset
- [ ] Publish

### 19. Configure Refresh Schedule

In Power BI Service:
```
Datasets → Settings
  • Refresh frequency: Daily
  • Refresh time: 2:00 AM
  • Notification: Email on failure
```

- [ ] Refresh schedule configured
- [ ] Notification email set
- [ ] Test refresh completed

### 20. Setup Row-Level Security (Optional)

If multiple organizations:
```
Report → Modeling → Manage Roles
```

- [ ] Roles created for each org
- [ ] DAX filters applied
- [ ] Users assigned to roles

### 21. Share Reports

```
Workspace → Reports → Share
```

- [ ] Recipients added
- [ ] Permissions set (View/Edit)
- [ ] Sharing confirmed

---

## Phase 7: Monitoring & Optimization ✓

### 22. Setup Performance Monitoring

```sql
-- Run in SQL Server
EXEC sp_UpdateAnalytics;
EXEC sp_UpdateStats;
```

- [ ] Stored procedures executed
- [ ] No errors in output
- [ ] Aggregate tables populated

### 23. Monitor Query Performance

In Power BI Desktop:
```
View → Performance Analyzer
  • Run report
  • Check query times
  • Identify slow visuals
```

- [ ] Performance baseline established
- [ ] Slow queries identified
- [ ] Optimizations applied

### 24. Create Alert Rules

In Power BI Service:
```
Alerts → Set alert
```

Examples:
- [ ] Alert if responses < 10/day
- [ ] Alert if error rate > 1%
- [ ] Alert if response time > 5s

- [ ] Alert rules configured
- [ ] Alert recipients set

---

## Phase 8: Documentation & Handover ✓

### 25. Document Data Dictionary

Create document with:
- [ ] All table names and purposes
- [ ] Column names and data types
- [ ] Relationship definitions
- [ ] Filter definitions
- [ ] Measure formulas

### 26. Create User Guide

Include:
- [ ] How to access reports
- [ ] How to navigate dashboards
- [ ] How to export data
- [ ] Common report scenarios
- [ ] Troubleshooting steps

### 27. Record Training Video (Optional)

- [ ] Record screen walkthrough
- [ ] Upload to SharePoint/Teams
- [ ] Share with team

### 28. Backup Configuration

```sql
-- Backup entire database
BACKUP DATABASE survey_db TO DISK = 'C:\Backups\survey_db.bak'
WITH COMPRESSION;

-- Backup transaction log
BACKUP LOG survey_db TO DISK = 'C:\Backups\survey_db_log.trn'
WITH COMPRESSION;
```

- [ ] Backup strategy documented
- [ ] Automated backups scheduled
- [ ] Backup location configured

---

## Phase 9: Go-Live ✓

### 29. Final Testing

In SQL Server:
```sql
-- Test new responses come through correctly
-- Test aggregate tables update
-- Verify no data issues
```

- [ ] QA testing completed
- [ ] All reports validated
- [ ] Performance acceptable
- [ ] No showstopping issues

### 30. Cutover Planning

- [ ] Cutover date scheduled
- [ ] Maintenance window planned (if needed)
- [ ] Rollback procedure documented
- [ ] Support team briefed

### 31. Go Live!

```bash
# 1. Stop SQLite version
# 2. Run migration
# 3. Update app.py connection
# 4. Start new version
# 5. Monitor for issues
```

- [ ] New version deployed
- [ ] Database connection verified
- [ ] Test submissions processed
- [ ] Power BI reports updated

### 32. Post-Launch Monitoring

- [ ] Monitor error logs for 24 hours
- [ ] Check response submissions
- [ ] Verify Power BI reports accurate
- [ ] Monitor query performance
- [ ] Be available for support calls

---

## Troubleshooting

### Issue: Power BI can't connect to SQL Server

**Solution:**
```sql
-- Verify database exists
SELECT * FROM sys.databases WHERE name='survey_db';

-- Verify user permissions
USE survey_db;
SELECT * FROM fn_my_permissions(NULL, 'DATABASE');

-- Verify SQL Server is running
-- Check Network Configuration in SQL Server Configuration Manager
```

### Issue: Data not refreshing in Power BI

```sql
-- Check refresh status
SELECT * FROM Audit_Changes ORDER BY ChangedAt DESC;

-- Manually run update
EXEC sp_UpdateAnalytics;
```

### Issue: Reports are slow

```sql
-- Enable query diagnostics
-- Use Performance Analyzer in Power BI Desktop
-- Check for missing indexes
DBCC SHOW_STATISTICS (Fact_SurveyAnswers, IDX_Answers_Question);
```

### Issue: Missing data in Power BI

```sql
-- Verify data exists
SELECT COUNT(*) FROM Fact_SurveyResponses;
SELECT COUNT(*) FROM Fact_SurveyAnswers;

-- Check for duplicate responses
SELECT UserSignature, COUNT(*) FROM Fact_SurveyResponses 
GROUP BY UserSignature HAVING COUNT(*) > 1;
```

---

## Success Criteria

✅ **Completed when:**
- [ ] All data migrated from SQLite to SQL Server
- [ ] All Power BI reports operational
- [ ] Data refreshing automatically on schedule
- [ ] Users can access reports in Power BI Service
- [ ] Performance meets requirements
- [ ] Backup strategy implemented
- [ ] Monitoring alerts configured
- [ ] Documentation complete

---

**Last Updated:** March 24, 2026  
**Status:** Ready for Implementation
