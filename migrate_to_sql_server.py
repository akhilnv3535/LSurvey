"""
SQLite to SQL Server Migration Script
Migrates survey data from SQLite (development) to SQL Server (production)
"""

import sqlite3
import pyodbc
from datetime import datetime
import json
import logging
from typing import List, Tuple

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SQLiteSQLServerMigrator:
    
    def __init__(self, sqlite_path: str, connection_string: str):
        """
        Initialize migrator with database connections
        
        Args:
            sqlite_path: Path to SQLite database (survey.db)
            connection_string: SQL Server connection string
                Example: "Driver={ODBC Driver 17 for SQL Server};
                         Server=SERVER_NAME;Database=survey_db;
                         UID=username;PWD=password"
        """
        self.sqlite_path = sqlite_path
        self.connection_string = connection_string
        self.sqlite_conn = None
        self.mssql_conn = None
        self.migration_stats = {
            'responses': 0,
            'answers': 0,
            'errors': 0,
            'warnings': 0
        }
    
    def connect_databases(self):
        """Establish connections to both databases"""
        try:
            # SQLite
            self.sqlite_conn = sqlite3.connect(self.sqlite_path)
            self.sqlite_conn.row_factory = sqlite3.Row
            logger.info(f"✓ Connected to SQLite: {self.sqlite_path}")
            
            # SQL Server
            self.mssql_conn = pyodbc.connect(self.connection_string)
            self.mssql_conn.autocommit = False
            logger.info("✓ Connected to SQL Server")
            
            return True
        except Exception as e:
            logger.error(f"✗ Connection failed: {e}")
            return False
    
    def migrate_responses(self):
        """Migrate response records from SQLite to SQL Server"""
        try:
            logger.info("\n📥 Starting response migration...")
            
            # Read from SQLite
            cursor = self.sqlite_conn.cursor()
            cursor.execute("""
                SELECT id, user_signature, submitted_at, ip_address, 
                       user_agent, browser_type, device_type, country, 
                       timezone_id, is_valid, is_admin_flagged, admin_notes
                FROM responses
                ORDER BY id
            """)
            
            responses = cursor.fetchall()
            logger.info(f"   Found {len(responses)} responses in SQLite")
            
            # Insert into SQL Server
            mssql_cursor = self.mssql_conn.cursor()
            batch_size = 100
            inserted = 0
            
            for i, row in enumerate(responses):
                try:
                    # Parse submitted_at datetime
                    submitted_dt = datetime.fromisoformat(row['submitted_at'])
                    
                    mssql_cursor.execute("""
                        INSERT INTO Fact_SurveyResponses 
                        (UserSignature, SubmittedDateTime, IPAddress, UserAgent, 
                         BrowserType, DeviceType, Country, TimezoneID, IsValid, 
                         IsAdminFlagged, AdminNotes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        row['user_signature'],
                        submitted_dt,
                        row['ip_address'],
                        row['user_agent'],
                        row['browser_type'],
                        row['device_type'],
                        row['country'],
                        row['timezone_id'],
                        bool(row['is_valid']),
                        bool(row['is_admin_flagged']),
                        row['admin_notes']
                    ))
                    
                    # Commit in batches
                    if (i + 1) % batch_size == 0:
                        self.mssql_conn.commit()
                        logger.info(f"   ✓ Inserted {i+1}/{len(responses)} responses")
                    
                    inserted += 1
                    
                except Exception as e:
                    self.mssql_conn.rollback()
                    logger.warning(f"   ⚠ Failed to insert response {row['id']}: {e}")
                    self.migration_stats['warnings'] += 1
            
            # Final commit
            self.mssql_conn.commit()
            self.migration_stats['responses'] = inserted
            logger.info(f"✓ Success: {inserted} responses migrated")
            
        except Exception as e:
            logger.error(f"✗ Response migration failed: {e}")
            self.migration_stats['errors'] += 1
    
    def migrate_answers(self):
        """Migrate answer records from SQLite to SQL Server"""
        try:
            logger.info("\n📥 Starting answer migration...")
            
            # Get response mapping (old_id -> new_id)
            logger.info("   Building response ID mappings...")
            cursor = self.sqlite_conn.cursor()
            cursor.execute("SELECT id, user_signature FROM responses")
            
            response_map = {}  # old_id -> new_id
            mssql_cursor = self.mssql_conn.cursor()
            
            for row in cursor.fetchall():
                # Find new ID by user_signature
                mssql_cursor.execute(
                    "SELECT ResponseID FROM Fact_SurveyResponses WHERE UserSignature = ?",
                    (row['user_signature'],)
                )
                result = mssql_cursor.fetchone()
                if result:
                    response_map[row['id']] = result[0]
            
            logger.info(f"   ✓ Mapped {len(response_map)} responses")
            
            # Read answers from SQLite
            cursor.execute("""
                SELECT id, response_id, question_id, answer_value, 
                       language_code, is_multi_select
                FROM answers
                ORDER BY id
            """)
            
            answers = cursor.fetchall()
            logger.info(f"   Found {len(answers)} answers in SQLite")
            
            # Insert into SQL Server
            batch_size = 500
            inserted = 0
            
            for i, row in enumerate(answers):
                try:
                    old_response_id = row['response_id']
                    
                    # Skip if response not in mapping
                    if old_response_id not in response_map:
                        logger.warning(f"   ⚠ No response mapping for answer response_id={old_response_id}")
                        self.migration_stats['warnings'] += 1
                        continue
                    
                    new_response_id = response_map[old_response_id]
                    
                    # Determine answer type and value
                    answer_text = row['answer_value']
                    answer_type = 'multi_select' if row['is_multi_select'] else 'single_select'
                    answer_numeric = None
                    
                    # Try to parse numeric if it looks like a number
                    try:
                        answer_numeric = float(answer_text)
                        answer_type = 'rating'
                    except (ValueError, TypeError):
                        pass
                    
                    mssql_cursor.execute("""
                        INSERT INTO Fact_SurveyAnswers
                        (ResponseID, QuestionID, LanguageCode, AnswerText, 
                         AnswerType, AnswerValueNumeric)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        new_response_id,
                        row['question_id'],
                        row['language_code'] or 'en',
                        answer_text,
                        answer_type,
                        answer_numeric
                    ))
                    
                    # Commit in batches
                    if (i + 1) % batch_size == 0:
                        self.mssql_conn.commit()
                        logger.info(f"   ✓ Inserted {i+1}/{len(answers)} answers")
                    
                    inserted += 1
                    
                except Exception as e:
                    self.mssql_conn.rollback()
                    logger.warning(f"   ⚠ Failed to insert answer {row['id']}: {e}")
                    self.migration_stats['warnings'] += 1
            
            # Final commit
            self.mssql_conn.commit()
            self.migration_stats['answers'] = inserted
            logger.info(f"✓ Success: {inserted} answers migrated")
            
        except Exception as e:
            logger.error(f"✗ Answer migration failed: {e}")
            self.migration_stats['errors'] += 1
    
    def populate_dimensions(self):
        """Populate dimension tables with reference data"""
        try:
            logger.info("\n📥 Populating dimensions...")
            
            mssql_cursor = self.mssql_conn.cursor()
            
            # 1. Populate Dim_Questions
            logger.info("   • Dim_Questions...")
            
            # Get unique questions from answers
            cursor = self.sqlite_conn.cursor()
            cursor.execute("SELECT DISTINCT question_id FROM answers")
            questions = [row[0] for row in cursor.fetchall()]
            
            for q_id in questions:
                mssql_cursor.execute(
                    "SELECT COUNT(*) FROM Dim_Questions WHERE QuestionID = ?",
                    (q_id,)
                )
                if mssql_cursor.fetchone()[0] == 0:
                    mssql_cursor.execute("""
                        INSERT INTO Dim_Questions (QuestionID, QuestionType)
                        VALUES (?, 'text')
                    """, (q_id,))
            
            # 2. Populate Dim_Date with last 2 years
            logger.info("   • Dim_Date...")
            from datetime import datetime, timedelta
            
            current_date = datetime.now().date()
            for i in range(730):
                d = current_date - timedelta(days=i)
                
                mssql_cursor.execute(
                    "SELECT COUNT(*) FROM Dim_Date WHERE DateKey = ?",
                    (d.strftime('%Y%m%d'),)
                )
                
                if mssql_cursor.fetchone()[0] == 0:
                    mssql_cursor.execute("""
                        INSERT INTO Dim_Date 
                        (DateKey, DateValue, Year, Quarter, Month, Day, DayOfWeek)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        d.strftime('%Y%m%d'),
                        d,
                        d.year,
                        (d.month - 1) // 3 + 1,
                        d.month,
                        d.day,
                        d.isoweekday()
                    ))
            
            # 3. Populate Dim_Geography (sample data)
            logger.info("   • Dim_Geography...")
            
            countries = {
                'US': 'United States',
                'CA': 'Canada',
                'GB': 'United Kingdom',
                'DE': 'Germany',
                'FR': 'France',
                'ES': 'Spain',
                'IT': 'Italy',
                'AU': 'Australia',
                'JP': 'Japan',
                'IN': 'India'
            }
            
            for code, name in countries.items():
                mssql_cursor.execute(
                    "SELECT COUNT(*) FROM Dim_Geography WHERE CountryCode = ?",
                    (code,)
                )
                
                if mssql_cursor.fetchone()[0] == 0:
                    mssql_cursor.execute("""
                        INSERT INTO Dim_Geography (CountryCode, CountryName)
                        VALUES (?, ?)
                    """, (code, name))
            
            self.mssql_conn.commit()
            logger.info("✓ Dimensions populated successfully")
            
        except Exception as e:
            logger.error(f"✗ Dimension population failed: {e}")
            self.migration_stats['errors'] += 1
    
    def verify_migration(self):
        """Verify data integrity after migration"""
        try:
            logger.info("\n✓ Verifying migration...")
            
            cursor = self.sqlite_conn.cursor()
            mssql_cursor = self.mssql_conn.cursor()
            
            # Compare counts
            cursor.execute("SELECT COUNT(*) FROM responses")
            sqlite_responses = cursor.fetchone()[0]
            
            mssql_cursor.execute("SELECT COUNT(*) FROM Fact_SurveyResponses")
            mssql_responses = mssql_cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM answers")
            sqlite_answers = cursor.fetchone()[0]
            
            mssql_cursor.execute("SELECT COUNT(*) FROM Fact_SurveyAnswers")
            mssql_answers = mssql_cursor.fetchone()[0]
            
            logger.info(f"  Responses:  SQLite={sqlite_responses}, SQL Server={mssql_responses}")
            logger.info(f"  Answers:    SQLite={sqlite_answers}, SQL Server={mssql_answers}")
            
            if sqlite_responses == mssql_responses and sqlite_answers == mssql_answers:
                logger.info("✓ Migration verified successfully!")
                return True
            else:
                logger.warning("⚠ Record counts don't match - review migration")
                return False
                
        except Exception as e:
            logger.error(f"✗ Verification failed: {e}")
            return False
    
    def print_summary(self):
        """Print migration summary"""
        logger.info("\n" + "="*60)
        logger.info("MIGRATION SUMMARY")
        logger.info("="*60)
        logger.info(f"Responses Migrated:  {self.migration_stats['responses']}")
        logger.info(f"Answers Migrated:    {self.migration_stats['answers']}")
        logger.info(f"Warnings:            {self.migration_stats['warnings']}")
        logger.info(f"Errors:              {self.migration_stats['errors']}")
        logger.info("="*60 + "\n")
    
    def run_migration(self):
        """Execute complete migration"""
        try:
            # Connect
            if not self.connect_databases():
                return False
            
            # Migrate data
            self.migrate_responses()
            self.migrate_answers()
            
            # Populate dimensions
            self.populate_dimensions()
            
            # Verify
            self.verify_migration()
            
            # Summary
            self.print_summary()
            
            return self.migration_stats['errors'] == 0
            
        except Exception as e:
            logger.error(f"✗ Migration failed: {e}")
            return False
        
        finally:
            # Close connections
            if self.sqlite_conn:
                self.sqlite_conn.close()
            if self.mssql_conn:
                self.mssql_conn.close()


if __name__ == "__main__":
    # Configuration
    SQLITE_PATH = "survey.db"
    SQL_SERVER_CONNECTION = (
        "Driver={ODBC Driver 17 for SQL Server};"
        "Server=YOUR_SERVER_NAME;"
        "Database=survey_db;"
        "UID=your_username;"
        "PWD=your_password"
    )
    
    # Alternative for Windows Authentication
    # SQL_SERVER_CONNECTION = (
    #     "Driver={ODBC Driver 17 for SQL Server};"
    #     "Server=YOUR_SERVER_NAME;"
    #     "Database=survey_db;"
    #     "Trusted_Connection=yes;"
    # )
    
    # Run migration
    migrator = SQLiteSQLServerMigrator(SQLITE_PATH, SQL_SERVER_CONNECTION)
    success = migrator.run_migration()
    
    exit(0 if success else 1)
