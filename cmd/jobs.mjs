#!/usr/bin/env node
/**
 * jobs.mjs — Query and filter your jobs.json
 *
 * Usage:
 *   node jobs.mjs                          # show all new jobs
 *   node jobs.mjs --category "L2"          # filter by category
 *   node jobs.mjs --company "Arbitrum"     # filter by company
 *   node jobs.mjs --search "golang"        # search in title
 *   node jobs.mjs --status applied         # filter by status
 *   node jobs.mjs --mark <url> applied     # mark a job as applied
 *   node jobs.mjs --stats                  # show scan stats
 */

import { readFileSync, writeFileSync, existsSync } from 'fs';

const JOBS_PATH     = 'data/jobs.json';
const SCAN_LOG_PATH = 'data/scan-log.json';
const FLAGGED_PATH  = 'data/flagged.json';

const args = process.argv.slice(2);

function argVal(flag) {
  const i = args.indexOf(flag);
  return i !== -1 ? args[i + 1]?.toLowerCase() : null;
}

function loadJobs() {
  if (!existsSync(JOBS_PATH)) return [];
  return JSON.parse(readFileSync(JOBS_PATH, 'utf-8'));
}

// ── Mark a job status ─────────────────────────────────────────────────
const markIdx = args.indexOf('--mark');
if (markIdx !== -1) {
  const url    = args[markIdx + 1];
  const status = args[markIdx + 2];
  if (!url || !status) {
    console.error('Usage: node jobs.mjs --mark <url> <status>');
    console.error('Status options: applied, skipped, interviewing, rejected, offer');
    process.exit(1);
  }
  const jobs = loadJobs();
  const job = jobs.find(j => j.url === url);
  if (!job) { console.error(`Job not found: ${url}`); process.exit(1); }
  job.status = status;
  job.status_updated = new Date().toISOString().slice(0, 10);
  writeFileSync(JOBS_PATH, JSON.stringify(jobs, null, 2));
  console.log(`✓ Marked "${job.title}" at ${job.company} as: ${status}`);
  process.exit(0);
}

// ── Stats ─────────────────────────────────────────────────────────────
if (args.includes('--stats')) {
  const jobs = loadJobs();
  const byStatus = {};
  const byCategory = {};
  for (const j of jobs) {
    byStatus[j.status] = (byStatus[j.status] || 0) + 1;
    byCategory[j.category] = (byCategory[j.category] || 0) + 1;
  }
  console.log(`\nJob Pipeline Stats`);
  console.log(`${'─'.repeat(40)}`);
  console.log(`Total tracked: ${jobs.length}\n`);
  console.log(`By status:`);
  for (const [s, n] of Object.entries(byStatus)) {
    console.log(`  ${s.padEnd(15)} ${n}`);
  }
  console.log(`\nBy category:`);
  for (const [c, n] of Object.entries(byCategory).sort((a,b) => b[1]-a[1])) {
    console.log(`  ${c.padEnd(20)} ${n}`);
  }
  if (existsSync(SCAN_LOG_PATH)) {
    const log = JSON.parse(readFileSync(SCAN_LOG_PATH, 'utf-8'));
    const last = log[log.length - 1];
    if (last) console.log(`\nLast scan: ${last.date} — ${last.results.length} companies`);
  }
  if (existsSync(FLAGGED_PATH)) {
    const flagged = JSON.parse(readFileSync(FLAGGED_PATH, 'utf-8'));
    console.log(`Flagged (no url): ${flagged.length} — run: node scan.mjs --flagged`);
  }
  process.exit(0);
}

// ── Filter and display ────────────────────────────────────────────────
let jobs = loadJobs();

const categoryFilter = argVal('--category');
const companyFilter  = argVal('--company');
const searchFilter   = argVal('--search');
const statusFilter   = argVal('--status') || 'new';

if (categoryFilter) jobs = jobs.filter(j => j.category.toLowerCase().includes(categoryFilter));
if (companyFilter)  jobs = jobs.filter(j => j.company.toLowerCase().includes(companyFilter));
if (searchFilter)   jobs = jobs.filter(j => j.title.toLowerCase().includes(searchFilter));
if (statusFilter)   jobs = jobs.filter(j => j.status === statusFilter);

if (jobs.length === 0) {
  console.log(`No jobs found with current filters.`);
  console.log(`Try: node jobs.mjs --status new`);
  process.exit(0);
}

// Group by category
const grouped = {};
for (const j of jobs) {
  (grouped[j.category] = grouped[j.category] || []).push(j);
}

console.log(`\nJobs (status: ${statusFilter}) — ${jobs.length} total`);
console.log(`${'─'.repeat(60)}`);

for (const [cat, list] of Object.entries(grouped)) {
  console.log(`\n[${cat}]`);
  for (const j of list) {
    console.log(`  ${j.company.padEnd(22)} ${j.title}`);
    if (j.location) console.log(`  ${''.padEnd(22)} 📍 ${j.location}`);
    console.log(`  ${''.padEnd(22)} ${j.url}`);
    console.log(`  ${''.padEnd(22)} found: ${j.found_at}  portal: ${j.portal_type}`);
    console.log('');
  }
}

console.log(`\nTo mark a job: node jobs.mjs --mark <url> applied`);
console.log(`Status options: applied | skipped | interviewing | rejected | offer`);
