export const DATA_DIR = process.env.DATA_DIR || './data';

export const COMPANIES_PATH =
    process.env.COMPANIES_PATH || `${DATA_DIR}/companies.json`;

export const PROFILE_PATH =
    process.env.PROFILE_PATH || `${DATA_DIR}/profile.json`;

export const JOBS_PATH =
    process.env.JOBS_PATH || `${DATA_DIR}/jobs.json`;

export const SCAN_LOG_PATH =
    process.env.SCAN_LOG_PATH || `${DATA_DIR}/scan-log.json`;

export const SCAN_READY_PATH =
    process.env.SCAN_READY_PATH ||
    `${DATA_DIR}/scan-ready-companies.json`;

export const UNSCANNABLE_PATH =
    process.env.UNSCANNABLE_PATH ||
    `${DATA_DIR}/unscannable-companies.json`;

export const METRICS_PATH =
    process.env.METRICS_PATH ||
    `${DATA_DIR}/company-metrics.json`;

export const SUPPORTED_PORTALS = (
    process.env.SUPPORTED_PORTALS ||
    'ashby,lever,greenhouse,breezy'
)
    .split(',')
    .map(v => v.trim())
    .filter(Boolean);

export const CONCURRENCY = Number(process.env.CONCURRENCY || 8);

export const TIMEOUT_MS = Number(process.env.TIMEOUT_MS || 12_000);

export const USER_AGENT =
    process.env.USER_AGENT ||
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36';