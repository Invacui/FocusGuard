CREATE TABLE IF NOT EXISTS blocked_apps (
  id INTEGER PRIMARY KEY,
  process_name TEXT NOT NULL UNIQUE,
  is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS blocked_sites (
  id INTEGER PRIMARY KEY,
  domain TEXT NOT NULL UNIQUE,
  is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS blocked_keywords (
  id INTEGER PRIMARY KEY,
  keyword TEXT NOT NULL UNIQUE,
  is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY,
  username TEXT NOT NULL UNIQUE,
  password_salt BLOB NOT NULL,
  password_hash BLOB NOT NULL
);

CREATE TABLE IF NOT EXISTS app_state (
  key TEXT PRIMARY KEY,
  value TEXT
);

CREATE TABLE IF NOT EXISTS schedules (
  id INTEGER PRIMARY KEY,
  day_of_week INTEGER NOT NULL,
  start_time TEXT NOT NULL,
  end_time TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS block_schedules (
  id INTEGER PRIMARY KEY,
  rule_type TEXT NOT NULL,
  days_csv TEXT,
  start_time TEXT,
  end_time TEXT,
  start_datetime TEXT,
  end_datetime TEXT,
  is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS logs (
  id INTEGER PRIMARY KEY,
  event TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);
