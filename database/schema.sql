
CREATE DATABASE IF NOT EXISTS apple_reviews_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE apple_reviews_db;

-- 1. Apps
CREATE TABLE IF NOT EXISTS apps (
    app_id BIGINT PRIMARY KEY,
    app_name VARCHAR(150) NOT NULL,
    category VARCHAR(100) NOT NULL,
    store_country CHAR(2) NOT NULL DEFAULT 'US'
);

-- 2. Collection runs
CREATE TABLE IF NOT EXISTS collection_runs (
    run_id VARCHAR(100) PRIMARY KEY,
    source VARCHAR(100) NOT NULL,
    store_country CHAR(2) NOT NULL,
    started_at DATETIME NULL,
    completed_at DATETIME NULL,
    status VARCHAR(20) NOT NULL
);

-- 3. Reviews
CREATE TABLE IF NOT EXISTS reviews (
    app_id BIGINT NOT NULL,
    review_id VARCHAR(100) NOT NULL,
    first_run_id VARCHAR(100) NOT NULL,
    rating TINYINT NOT NULL,
    review_title TEXT,
    review_text TEXT NOT NULL,
    review_date DATETIME NOT NULL,
    app_version VARCHAR(100),
    language VARCHAR(20),

    PRIMARY KEY (app_id, review_id),

    CONSTRAINT fk_reviews_app
        FOREIGN KEY (app_id)
        REFERENCES apps(app_id),

    CONSTRAINT fk_reviews_run
        FOREIGN KEY (first_run_id)
        REFERENCES collection_runs(run_id),

    CONSTRAINT chk_rating
        CHECK (rating BETWEEN 1 AND 5)
);

CREATE INDEX idx_reviews_date
ON reviews(review_date);

CREATE INDEX idx_reviews_language
ON reviews(language);

CREATE INDEX idx_reviews_run
ON reviews(first_run_id);
