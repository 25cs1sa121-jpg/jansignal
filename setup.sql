-- JanSignal: run once in Snowflake with "Run all". Safe to run again.
USE ROLE ACCOUNTADMIN;
USE WAREHOUSE COMPUTE_WH;
USE SCHEMA JANSIGNAL.PUBLIC;

-- 1. Extra columns for complaints sent through the website.
ALTER TABLE COMPLAINTS ADD COLUMN IF NOT EXISTS PLACE VARCHAR;
ALTER TABLE COMPLAINTS ADD COLUMN IF NOT EXISTS SOURCE VARCHAR;
ALTER TABLE COMPLAINTS ADD COLUMN IF NOT EXISTS CREATED_AT TIMESTAMP_LTZ;

-- 2. Places the app recognises.
CREATE OR REPLACE TABLE PLACES (PLACE VARCHAR);
INSERT INTO PLACES VALUES
  ('Napier Town'),
  ('Wright Town'),
  ('Madan Mahal'),
  ('Civil Lines'),
  ('Shastri Colony'),
  ('Gandhi Nagar'),
  ('Model Town'),
  ('Kotwali'),
  ('Adhartal'),
  ('Sector 7'),
  ('Ward 12'),
  ('Varanasi'),
  ('Patna'),
  ('Jabalpur'),
  ('Gwalior'),
  ('Raipur'),
  ('Nagpur'),
  ('Kanpur'),
  ('Indore'),
  ('Ranchi'),
  ('Bhopal'),
  ('Jaipur'),
  ('Lucknow');

-- 3. Adds a place and a safety flag to every complaint.
CREATE OR REPLACE VIEW COMPLAINTS_ENRICHED AS
SELECT c.GRIEVANCE_ID, c.COMPLAINT_TEXT, c.CATEGORY,
       COALESCE(c.PLACE, p.PLACE, 'Not mentioned') AS PLACE,
       COALESCE(c.SOURCE, 'kaggle') AS SOURCE,
       c.CREATED_AT,
       LOWER(c.COMPLAINT_TEXT) LIKE ANY (
           '%accident%',
           '%दुर्घटना%',
           '%khatra%',
           '%khatar%',
           '%खतर%',
           '%danger%',
           '%unsafe%',
           '%blast%',
           '%shock%',
           '%emergency%',
           '%bimari%',
           '%बीमारी%',
           '%संक्रमण%',
           '%महामारी%',
           '%सीवर के पानी%',
           '%wire loose%',
           '%injur%',
           '%eve teasing%',
           '%snatching%',
           '%आतंक%'
       ) AS IS_SAFETY
FROM COMPLAINTS c
LEFT JOIN PLACES p ON CONTAINS(LOWER(c.COMPLAINT_TEXT), LOWER(p.PLACE))
QUALIFY ROW_NUMBER() OVER (PARTITION BY c.GRIEVANCE_ID ORDER BY p.PLACE) = 1;

-- 4. Ranks hotspots. A normal complaint is 1 point, a safety complaint is 3.
CREATE OR REPLACE VIEW HOTSPOTS AS
SELECT CATEGORY, PLACE,
       COUNT(*) AS COMPLAINTS,
       COUNT_IF(IS_SAFETY) AS SAFETY_COMPLAINTS,
       COUNT(*) + 2 * COUNT_IF(IS_SAFETY) AS PRIORITY_SCORE,
       RANK() OVER (ORDER BY COUNT(*) + 2 * COUNT_IF(IS_SAFETY) DESC) AS PRIORITY_RANK
FROM COMPLAINTS_ENRICHED
WHERE PLACE <> 'Not mentioned'
GROUP BY CATEGORY, PLACE;

-- 5. A limited login for the website: it can read, and add complaints. It cannot delete.
CREATE ROLE IF NOT EXISTS JANSIGNAL_APP_ROLE;
GRANT USAGE ON WAREHOUSE COMPUTE_WH TO ROLE JANSIGNAL_APP_ROLE;
GRANT USAGE ON DATABASE JANSIGNAL TO ROLE JANSIGNAL_APP_ROLE;
GRANT USAGE ON SCHEMA JANSIGNAL.PUBLIC TO ROLE JANSIGNAL_APP_ROLE;
GRANT SELECT ON VIEW COMPLAINTS_ENRICHED TO ROLE JANSIGNAL_APP_ROLE;
GRANT SELECT ON VIEW HOTSPOTS TO ROLE JANSIGNAL_APP_ROLE;
GRANT INSERT ON TABLE COMPLAINTS TO ROLE JANSIGNAL_APP_ROLE;

CREATE USER IF NOT EXISTS JANSIGNAL_APP TYPE = SERVICE;
ALTER USER JANSIGNAL_APP SET
  DEFAULT_ROLE = JANSIGNAL_APP_ROLE
  DEFAULT_WAREHOUSE = COMPUTE_WH
  RSA_PUBLIC_KEY = 'MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAtyupx7vnmopMIn7w3dMAYavBMHdc6Qd07JSHWCifL64L74hzIWciZMhcE38XLTL+Xzrl9/5sqllZRSTSoqMFU6KGr4GhKJ6GMmVXhor13sRHV0Q1XuIL5dfdsajDEp5DtjmA6g/uJf2NMIMlBGT2hIbwgGwV17kvW59KfUHB29HjzSfh9qFi1y/su2hPcqYtzzvGHYPj7W7gOzcm5EAQA5h7vBA5f922dgcLOSunthSoMjXwg32RgPGcMiG6fC7nb7w3DA+1oYIRsu7AhhuSQpzjPy2RxwiQJupx0JGjVF8hbPa3wx66osG1y8nytmJ7e3on4ypo9s0rClEg4XPosQIDAQAB';
GRANT ROLE JANSIGNAL_APP_ROLE TO USER JANSIGNAL_APP;

-- Check: the 10 most urgent hotspots.
SELECT * FROM HOTSPOTS ORDER BY PRIORITY_RANK LIMIT 10;
