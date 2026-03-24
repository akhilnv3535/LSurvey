-- ==================================================
-- SQL Server Survey Database - Power BI Optimized
-- ==================================================
-- Production-ready schema for Power BI integration
-- Created: March 24, 2026
-- ==================================================

-- ==================== FACT TABLES ====================

-- Main responses fact table
CREATE TABLE [dbo].[Fact_SurveyResponses] (
    [ResponseID] INT PRIMARY KEY IDENTITY(1,1),
    [UserSignature] VARCHAR(64) NOT NULL UNIQUE,
    [SubmittedDate] DATE NOT NULL,
    [SubmittedTime] TIME NOT NULL,
    [SubmittedDateTime] DATETIME2 NOT NULL,
    [IPAddress] VARCHAR(45),
    [UserAgent] VARCHAR(512),
    [BrowserType] VARCHAR(50),
    [DeviceType] VARCHAR(50),
    [OperatingSystem] VARCHAR(100),
    [TimezoneID] VARCHAR(50),
    [Country] VARCHAR(2),
    [Region] VARCHAR(50),
    [IsValid] BIT DEFAULT 1,
    [IsAdminFlagged] BIT DEFAULT 0,
    [AdminNotes] NVARCHAR(1000),
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    [LastModifiedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    -- Indexes
    INDEX [IDX_UserSignature] ON [UserSignature],
    INDEX [IDX_SubmittedDate] ON [SubmittedDate],
    INDEX [IDX_Country] ON [Country],
    INDEX [IDX_IsValid] ON [IsValid]
);

-- Individual answers fact table (normalized for analytics)
CREATE TABLE [dbo].[Fact_SurveyAnswers] (
    [AnswerID] INT PRIMARY KEY IDENTITY(1,1),
    [ResponseID] INT NOT NULL,
    [QuestionID] VARCHAR(10) NOT NULL,
    [QuestionNumber] INT NOT NULL,
    [AnswerIndex] INT,
    [AnswerText] NVARCHAR(1000) NOT NULL,
    [AnswerType] VARCHAR(20),  -- 'text', 'single_select', 'multi_select', 'rating'
    [AnswerValueNumeric] INT,
    [LanguageCode] VARCHAR(5),
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    FOREIGN KEY ([ResponseID]) REFERENCES [dbo].[Fact_SurveyResponses],
    INDEX [IDX_ResponseID] ON [ResponseID],
    INDEX [IDX_QuestionID] ON [QuestionID],
    INDEX [IDX_AnswerText] ON [AnswerText]
);

-- ==================== DIMENSION TABLES ====================

-- Questions dimension for tracking question metadata
CREATE TABLE [dbo].[Dim_Questions] (
    [QuestionKey] INT PRIMARY KEY IDENTITY(1,1),
    [QuestionID] VARCHAR(10) NOT NULL UNIQUE,
    [QuestionNumber] INT NOT NULL,
    [QuestionType] VARCHAR(20),  -- 'text', 'radio', 'checkbox', 'rating', 'hearts'
    [IsMultiSelect] BIT,
    [Section] VARCHAR(100),
    [IsRequired] BIT DEFAULT 1,
    [SortOrder] INT,
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    INDEX [IDX_QuestionID] ON [QuestionID]
);

-- Question text in multiple languages
CREATE TABLE [dbo].[Dim_QuestionText] (
    [QuestionTextKey] INT PRIMARY KEY IDENTITY(1,1),
    [QuestionKey] INT NOT NULL,
    [LanguageCode] VARCHAR(5) NOT NULL,  -- 'en', 'de', 'es', 'pt'
    [QuestionText] NVARCHAR(1000) NOT NULL,
    [HintText] NVARCHAR(500),
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    FOREIGN KEY ([QuestionKey]) REFERENCES [dbo].[Dim_Questions],
    UNIQUE ([QuestionKey], [LanguageCode]),
    INDEX [IDX_LanguageCode] ON [LanguageCode]
);

-- Answer options dimension
CREATE TABLE [dbo].[Dim_AnswerOptions] (
    [OptionKey] INT PRIMARY KEY IDENTITY(1,1),
    [QuestionKey] INT NOT NULL,
    [OptionIndex] INT NOT NULL,
    [LanguageCode] VARCHAR(5) NOT NULL,
    [OptionText] NVARCHAR(500) NOT NULL,
    [OptionValue] VARCHAR(100),
    [IsSortable] BIT DEFAULT 0,
    [NumericValue] INT,
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    FOREIGN KEY ([QuestionKey]) REFERENCES [dbo].[Dim_Questions],
    UNIQUE ([QuestionKey], [OptionIndex], [LanguageCode]),
    INDEX [IDX_QuestionKey] ON [QuestionKey]
);

-- Date dimension for time-based analysis
CREATE TABLE [dbo].[Dim_Date] (
    [DateKey] INT PRIMARY KEY,  -- YYYYMMDD format
    [FullDate] DATE NOT NULL UNIQUE,
    [Year] INT NOT NULL,
    [Quarter] INT NOT NULL,
    [Month] INT NOT NULL,
    [MonthName] VARCHAR(20) NOT NULL,
    [DayOfMonth] INT NOT NULL,
    [DayOfWeek] INT NOT NULL,
    [DayName] VARCHAR(20) NOT NULL,
    [WeekNumber] INT NOT NULL,
    [IsWeekend] BIT,
    [IsHoliday] BIT DEFAULT 0,
    
    INDEX [IDX_FullDate] ON [FullDate]
);

-- Timezone dimension
CREATE TABLE [dbo].[Dim_Timezone] (
    [TimezoneKey] INT PRIMARY KEY IDENTITY(1,1),
    [TimezoneID] VARCHAR(50) NOT NULL UNIQUE,
    [TimezoneDisplayName] VARCHAR(100),
    [UTCOffset] INT,
    [IsDaylightSavings] BIT,
    
    INDEX [IDX_TimezoneID] ON [TimezoneID]
);

-- Geographic dimension
CREATE TABLE [dbo].[Dim_Geography] (
    [GeographyKey] INT PRIMARY KEY IDENTITY(1,1),
    [CountryCode] VARCHAR(2),
    [CountryName] VARCHAR(100),
    [Region] VARCHAR(100),
    [Continent] VARCHAR(50),
    [CreatedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    INDEX [IDX_CountryCode] ON [CountryCode]
);

-- ==================== AGGREGATE TABLES ====================

-- Daily response summary for performance
CREATE TABLE [dbo].[Agg_DailyResponseSummary] (
    [DailyResponseKey] INT PRIMARY KEY IDENTITY(1,1),
    [SubmittedDate] DATE NOT NULL UNIQUE,
    [TotalResponses] INT DEFAULT 0,
    [ValidResponses] INT DEFAULT 0,
    [InvalidResponses] INT DEFAULT 0,
    [UniqueUsers] INT DEFAULT 0,
    [AvgCompletionTime] INT,
    [LastUpdated] DATETIME2 DEFAULT GETUTCDATE(),
    
    INDEX [IDX_SubmittedDate] ON [SubmittedDate]
);

-- Question analytics summary
CREATE TABLE [dbo].[Agg_QuestionAnalytics] (
    [QuestionAnalyticsKey] INT PRIMARY KEY IDENTITY(1,1),
    [QuestionID] VARCHAR(10) NOT NULL,
    [LanguageCode] VARCHAR(5),
    [TotalAnswers] INT DEFAULT 0,
    [UniqueAnswers] INT DEFAULT 0,
    [MostCommonAnswer] NVARCHAR(1000),
    [MostCommonAnswerPercentage] DECIMAL(5,2),
    [AverageNumericValue] DECIMAL(10,2),
    [LastUpdated] DATETIME2 DEFAULT GETUTCDATE(),
    
    UNIQUE ([QuestionID], [LanguageCode]),
    INDEX [IDX_QuestionID] ON [QuestionID]
);

-- ==================== SOFT DELETES & AUDIT ====================

-- Audit table for tracking changes
CREATE TABLE [dbo].[Audit_Changes] (
    [AuditID] INT PRIMARY KEY IDENTITY(1,1),
    [TableName] VARCHAR(100) NOT NULL,
    [RecordID] INT,
    [ChangeType] VARCHAR(10),  -- 'INSERT', 'UPDATE', 'DELETE'
    [ChangedFields] NVARCHAR(MAX),
    [OldValues] NVARCHAR(MAX),
    [NewValues] NVARCHAR(MAX),
    [ChangedBy] VARCHAR(100),
    [ChangedDate] DATETIME2 DEFAULT GETUTCDATE(),
    
    INDEX [IDX_TableName] ON [TableName],
    INDEX [IDX_ChangedDate] ON [ChangedDate]
);

-- ==================== VIEWS FOR POWER BI ====================

-- Main survey response view
CREATE VIEW [dbo].[V_SurveyResponses] AS
SELECT 
    r.[ResponseID],
    r.[UserSignature],
    r.[SubmittedDate],
    r.[SubmittedTime],
    r.[SubmittedDateTime],
    r.[IPAddress],
    r.[UserAgent],
    r.[BrowserType],
    r.[DeviceType],
    r.[OperatingSystem],
    r.[TimezoneID],
    g.[CountryName],
    g.[Region],
    r.[IsValid],
    r.[IsAdminFlagged],
    r.[CreatedDate],
    r.[LastModifiedDate]
FROM [dbo].[Fact_SurveyResponses] r
LEFT JOIN [dbo].[Dim_Geography] g ON r.[Country] = g.[CountryCode];

-- Answers with question details view
CREATE VIEW [dbo].[V_SurveyAnswersDetail] AS
SELECT 
    a.[AnswerID],
    a.[ResponseID],
    q.[QuestionNumber],
    a.[QuestionID],
    qt.[QuestionText],
    a.[AnswerText],
    a.[AnswerType],
    a.[AnswerValueNumeric],
    a.[LanguageCode],
    a.[CreatedDate]
FROM [dbo].[Fact_SurveyAnswers] a
JOIN [dbo].[Dim_Questions] q ON a.[QuestionID] = q.[QuestionID]
LEFT JOIN [dbo].[Dim_QuestionText] qt ON q.[QuestionKey] = qt.[QuestionKey] 
    AND a.[LanguageCode] = qt.[LanguageCode];

-- Response completion view
CREATE VIEW [dbo].[V_ResponseCompletion] AS
SELECT 
    r.[ResponseID],
    r.[SubmittedDate],
    COUNT(DISTINCT a.[QuestionID]) as [QuestionsAnswered],
    COUNT(CASE WHEN a.[AnswerText] IS NOT NULL THEN 1 END) as [TotalAnswers],
    AVG(CAST(a.[AnswerValueNumeric] AS FLOAT)) as [AvgRating]
FROM [dbo].[Fact_SurveyResponses] r
JOIN [dbo].[Fact_SurveyAnswers] a ON r.[ResponseID] = a.[ResponseID]
GROUP BY r.[ResponseID], r.[SubmittedDate];

-- ==================== INDEXES ====================

-- Create clustered columnstore index for analytics
CREATE CLUSTERED COLUMNSTORE INDEX [IDX_ColumnStore_Answers]
ON [dbo].[Fact_SurveyAnswers]
WHERE [IsAdminFlagged] = 0;

-- ==================== STORED PROCEDURES ====================

-- Procedure to migrate data from flat storage
CREATE PROCEDURE [dbo].[sp_ImportSurveyData]
    @SourceTable VARCHAR(100),
    @LanguageCode VARCHAR(5) = 'en'
AS
BEGIN
    SET NOCOUNT ON;
    
    INSERT INTO [dbo].[Fact_SurveyResponses] 
        ([UserSignature], [SubmittedDate], [SubmittedTime], [SubmittedDateTime], 
         [IPAddress], [UserAgent], [IsValid])
    SELECT DISTINCT
        user_signature,
        CAST(submitted_at AS DATE),
        CAST(submitted_at AS TIME),
        submitted_at,
        ip_address,
        user_agent,
        1
    FROM [dbo].[Fact_SurveyAnswers];
END;

-- Statistics calculation procedure
CREATE PROCEDURE [dbo].[sp_UpdateAnalytics]
AS
BEGIN
    SET NOCOUNT ON;
    
    -- Update daily summary
    MERGE INTO [dbo].[Agg_DailyResponseSummary] AS target
    USING (
        SELECT 
            CAST(SubmittedDateTime AS DATE) as SubmittedDate,
            COUNT(*) as TotalResponses,
            COUNT(CASE WHEN IsValid = 1 THEN 1 END) as ValidResponses,
            COUNT(CASE WHEN IsValid = 0 THEN 1 END) as InvalidResponses,
            COUNT(DISTINCT UserSignature) as UniqueUsers
        FROM [dbo].[Fact_SurveyResponses]
        GROUP BY CAST(SubmittedDateTime AS DATE)
    ) AS source
    ON target.[SubmittedDate] = source.[SubmittedDate]
    WHEN MATCHED THEN
        UPDATE SET [TotalResponses] = source.[TotalResponses],
                   [ValidResponses] = source.[ValidResponses],
                   [InvalidResponses] = source.[InvalidResponses],
                   [UniqueUsers] = source.[UniqueUsers],
                   [LastUpdated] = GETUTCDATE()
    WHEN NOT MATCHED THEN
        INSERT ([SubmittedDate], [TotalResponses], [ValidResponses], 
                [InvalidResponses], [UniqueUsers])
        VALUES (source.[SubmittedDate], source.[TotalResponses], 
                source.[ValidResponses], source.[InvalidResponses], 
                source.[UniqueUsers]);
                
    -- Update question analytics
    MERGE INTO [dbo].[Agg_QuestionAnalytics] AS target
    USING (
        SELECT 
            QuestionID,
            LanguageCode,
            COUNT(*) as TotalAnswers,
            COUNT(DISTINCT AnswerText) as UniqueAnswers,
            (SELECT TOP 1 AnswerText 
             FROM [dbo].[Fact_SurveyAnswers] fa2 
             WHERE fa2.QuestionID = a.QuestionID 
             GROUP BY AnswerText 
             ORDER BY COUNT(*) DESC) as MostCommonAnswer,
            AVG(CAST(AnswerValueNumeric AS FLOAT)) as AvgNumericValue
        FROM [dbo].[Fact_SurveyAnswers] a
        GROUP BY QuestionID, LanguageCode
    ) AS source
    ON target.[QuestionID] = source.[QuestionID] 
       AND target.[LanguageCode] = source.[LanguageCode]
    WHEN MATCHED THEN
        UPDATE SET [TotalAnswers] = source.[TotalAnswers],
                   [UniqueAnswers] = source.[UniqueAnswers],
                   [MostCommonAnswer] = source.[MostCommonAnswer],
                   [AverageNumericValue] = source.[AvgNumericValue],
                   [LastUpdated] = GETUTCDATE()
    WHEN NOT MATCHED THEN
        INSERT ([QuestionID], [LanguageCode], [TotalAnswers], [UniqueAnswers], 
                [MostCommonAnswer], [AverageNumericValue])
        VALUES (source.[QuestionID], source.[LanguageCode], source.[TotalAnswers],
                source.[UniqueAnswers], source.[MostCommonAnswer], 
                source.[AvgNumericValue]);
END;

-- ==================== PERMISSIONS ====================

-- Create read-only role for Power BI
CREATE ROLE [PowerBI_Reader];
GRANT SELECT ON SCHEMA::[dbo] TO [PowerBI_Reader];
GRANT EXECUTE ON SCHEMA::[dbo] TO [PowerBI_Reader];

-- Deny write permissions
DENY INSERT, UPDATE, DELETE ON SCHEMA::[dbo] TO [PowerBI_Reader];
