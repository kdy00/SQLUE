-- Case 002: The Lost Wallet
-- Run with: PRAGMA foreign_keys = ON;

CREATE TABLE students (
    student_id INTEGER PRIMARY KEY,
    name       TEXT    NOT NULL,
    height     INTEGER NOT NULL  -- cm
);

CREATE TABLE booth_participants (
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    booth      TEXT    NOT NULL  -- 'height_prize', 'goods', 'lottery'
);

CREATE TABLE lottery_results (
    student_id INTEGER NOT NULL REFERENCES students(student_id),
    prize_rank INTEGER NOT NULL
);
