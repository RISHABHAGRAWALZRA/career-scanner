#!/usr/bin/env node
/**
 * scan.mjs — Universal Web3 Job Scanner
 *
 * Supports: Ashby, Lever, Greenhouse, Breezy, custom HTML scraping
 * Flags: no_url, social_only, gem, notion (manual check needed)
 * Output: data/jobs.json, data/scan-log.json, data/flagged.json
 *
 * Usage:
 *   node scan.mjs                        # scan all enabled
 *   node scan.mjs --category "L2"        # scan one category
 *   node scan.mjs --company "Arbitrum"   # scan one company
 *   node scan.mjs --type ashby           # scan by portal type
 *   node scan.mjs --dry-run              # preview only
 *   node scan.mjs --flagged              # show flagged companies
 */

import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'fs';

import { COMPANIES_PATH, JOBS_PATH, SCAN_LOG_PATH, FLAGGED_PATH, CONCURRENCY, SCAN_READY_PATH, UNSCANNABLE_PATH, SUPPORTED_PORTALS } from '../src/constants.mjs';
import { portalScanners } from '../src/portals.mjs';

// ── Config ──────────────────────────────────────────────────────────

mkdirSync('data', { recursive: true });

// ── Args ─────────────────────────────────────────────────────────────

const args = process.argv.slice(2);
const isDryRun = args.includes('--dry-run');
const showFlagged = args.includes('--flagged');
const categoryFlag = argVal('--category');
const companyFlag = argVal('--company');
const typeFlag = argVal('--type');

function argVal(flag) {
  const i = args.indexOf(flag);
  return i !== -1 ? args[i + 1]?.toLowerCase() : null;
}

// ── Title filter (your profile) ──────────────────────────────────────

const TITLE_POSITIVE = [
  'backend', 'software engineer', 'protocol', 'blockchain engineer',
  'integration', 'solutions engineer', 'developer experience', 'devex',
  'developer tools', 'platform engineer', 'infrastructure', 'golang',
  'rust engineer', 'distributed systems', 'sequencer', 'fullstack',
  'full stack', 'full-stack', 'node', 'core engineer', 'systems engineer',
];

const TITLE_NEGATIVE = [
  'frontend', 'mobile', 'ios', 'android', 'designer', 'ux', 'ui',
  'marketing', 'finance', 'legal', 'recruiter', 'hr', 'office',
  'sales', 'account executive', 'business development', 'data analyst',
  'data scientist', 'product manager', 'community', 'social media',
  'content', 'copywriter', 'seo',
];

function matchesTitle(title) {
  const t = title.toLowerCase();
  if (TITLE_NEGATIVE.some(k => t.includes(k))) return false;
  if (TITLE_POSITIVE.length === 0) return true;
  return TITLE_POSITIVE.some(k => t.includes(k));
}

// Filter targets
function getCompanyIssue(company) {
  if (company.enabled === false) {
    return 'disabled';
  }

  if (!company.name) {
    return 'missing_company_name';
  }

  if (!company.portal_type) {
    return 'missing_portal_type';
  }

  if (!SUPPORTED_PORTALS.includes(company.portal_type)) {
    return 'unsupported_portal';
  }

  if (!company.url || company.url.trim() === '') {
    return 'missing_url';
  }

  return null;
}


// ── Dispatch by portal type ───────────────────────────────────────────

async function scanCompany(company) {
  return portalScanners[company.portal_type](company);
}

// ── Dedup ─────────────────────────────────────────────────────────────

function loadExistingJobs() {
  if (!existsSync(JOBS_PATH)) return new Set();
  const jobs = JSON.parse(readFileSync(JOBS_PATH, 'utf-8'));
  return new Set(jobs.map(j => j.url || `${j.company}::${j.title}`));
}

// ── Parallel runner ───────────────────────────────────────────────────

async function runConcurrent(tasks, limit) {
  const results = [];
  let i = 0;
  async function next() {
    while (i < tasks.length) {
      const task = tasks[i++];
      results.push(await task());
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, tasks.length) }, next));
  return results;
}

// ── Main ──────────────────────────────────────────────────────────────

async function main() {
  // Load companies
  if (!existsSync(COMPANIES_PATH)) {
    console.error(`Error: ${COMPANIES_PATH} not found.`);
    process.exit(1);
  }
  const allCompanies = JSON.parse(readFileSync(COMPANIES_PATH, 'utf-8'));

  // Show flagged companies and exit
  if (showFlagged) {
    const flagged = allCompanies.filter(c => ['no_url', 'social_only', 'notion', 'gem'].includes(c.portal_type));
    console.log(`\nFlagged companies (${flagged.length}) — need manual URL check:\n`);
    const byCategory = {};
    for (const c of flagged) {
      (byCategory[c.category] = byCategory[c.category] || []).push(c);
    }
    for (const [cat, list] of Object.entries(byCategory)) {
      console.log(`  [${cat}]`);
      for (const c of list) {
        console.log(`    ${c.portal_type === 'no_url' ? '❓ no url  ' : '🔗 social  '} ${c.name}`);
      }
    }
    console.log('\nTo fix: update companies.json with the correct careers URL for each company.');
    return;
  }

  // Preprocess companies
  const scannable = [];
  const unscannable = [];

  for (const company of allCompanies) {
    const issue = getCompanyIssue(company);

    if (issue) {
      unscannable.push({
        ...company,
        issue,
      });
    } else {
      scannable.push(company);
    }
  }

  // Build preprocessing metrics
  const issueMetrics = {};

  for (const company of unscannable) {
    issueMetrics[company.issue] = (issueMetrics[company.issue] || 0) + 1;
  }

  const metrics = {
    total_companies: allCompanies.length,
    scannable: scannable.length,
    unscannable: unscannable.length,
    coverage_percent:
      allCompanies.length === 0
        ? 0
        : Number(((scannable.length / allCompanies.length) * 100).toFixed(2)),

    unsupported_breakdown: issueMetrics,
  };


  // Save preprocessing outputs
  writeFileSync(SCAN_READY_PATH, JSON.stringify(scannable, null, 2));
  writeFileSync(UNSCANNABLE_PATH, JSON.stringify(unscannable, null, 2));

  let targets = scannable;


  if (categoryFlag) targets = targets.filter(c => c.category.toLowerCase().includes(categoryFlag));
  if (companyFlag) targets = targets.filter(c => c.name.toLowerCase().includes(companyFlag));
  if (typeFlag) targets = targets.filter(c => c.portal_type === typeFlag);

  //const flaggedCount = allCompanies.filter(c => ['no_url', 'social_only', 'notion', 'gem'].includes(c.portal_type)).length;
  const flaggedCount = unscannable.length;

  console.log(`\n🔍 Web3 Job Scanner`);
  console.log(`${'─'.repeat(50)}`);
  console.log(`Total companies:    ${metrics.total_companies}`);
  console.log(`Scannable:          ${metrics.scannable}`);
  console.log(`Unscannable:        ${metrics.unscannable}`);
  console.log(`Coverage:           ${metrics.coverage_percent}%`);

  console.log(`\nUnsupported breakdown:`);

  const sortedIssues = Object.entries(metrics.unsupported_breakdown)
    .sort((a, b) => b[1] - a[1]);

  for (const [issue, count] of sortedIssues) {
    console.log(`  - ${issue.padEnd(24)} ${count}`);
  }

  console.log(`\nCompanies to scan:  ${targets.length}`);
  console.log(`Review:             data/unscannable-companies.json`);




  if (isDryRun) console.log(`Mode:               DRY RUN`);
  console.log('');

  // Load existing jobs for dedup
  const seenKeys = loadExistingJobs();
  const existingJobs = existsSync(JOBS_PATH)
    ? JSON.parse(readFileSync(JOBS_PATH, 'utf-8'))
    : [];

  // Scan
  const date = new Date().toISOString().slice(0, 10);
  const newJobs = [];
  const errors = [];
  const scanResults = [];

  const tasks = targets.map(company => async () => {
    const start = Date.now();
    try {
      const allJobs = await scanCompany(company);
      if (allJobs === null) return; // flagged type

      const matched = allJobs.filter(j => matchesTitle(j.title));
      const fresh = matched.filter(j => {
        const key = j.url || `${company.name}::${j.title}`;
        if (seenKeys.has(key)) return false;
        seenKeys.add(key);
        return true;
      });

      const result = {
        company: company.name,
        category: company.category,
        portal_type: company.portal_type,
        total_found: allJobs.length,
        matched_filter: matched.length,
        new_jobs: fresh.length,
        duration_ms: Date.now() - start,
        status: 'ok',
        scanned_at: new Date().toISOString(),
      };
      scanResults.push(result);

      for (const j of fresh) {
        newJobs.push({
          title: j.title,
          company: company.name,
          category: company.category,
          url: j.url || company.url,
          location: j.location || '',
          team: j.team || '',
          portal_type: company.portal_type,
          found_at: date,
          status: 'new',
        });
      }

      const icon = fresh.length > 0 ? '✦' : '·';
      console.log(`  ${icon} ${company.name.padEnd(28)} ${String(allJobs.length).padStart(3)} total  ${String(matched.length).padStart(3)} matched  ${fresh.length > 0 ? `\x1b[32m+${fresh.length} new\x1b[0m` : '  0 new'}`);

    } catch (err) {
      const isHard = err.message.includes('HTTP 4');
      errors.push({
        company: company.name,
        category: company.category,
        url: company.url,
        portal_type: company.portal_type,
        error: err.message,
        is_hard_error: isHard,
        scanned_at: new Date().toISOString(),
      });
      console.log(`  ✗ ${company.name.padEnd(28)} ${isHard ? '\x1b[31mFAILED\x1b[0m' : '\x1b[33mtimeout\x1b[0m'} — ${err.message.slice(0, 60)}`);
    }
  });

  await runConcurrent(tasks, CONCURRENCY);

  // Write outputs
  if (!isDryRun) {
    // Merge new jobs with existing
    const allJobs = [...existingJobs, ...newJobs];
    writeFileSync(JOBS_PATH, JSON.stringify(allJobs, null, 2));

    // Update scan log
    const scanLog = existsSync(SCAN_LOG_PATH)
      ? JSON.parse(readFileSync(SCAN_LOG_PATH, 'utf-8'))
      : [];
    scanLog.push({ date, results: scanResults, errors });
    writeFileSync(SCAN_LOG_PATH, JSON.stringify(scanLog, null, 2));

    // Update flagged list
    writeFileSync(FLAGGED_PATH, JSON.stringify(unscannable, null, 2));
  }

  // Summary
  const totalFound = scanResults.reduce((s, r) => s + r.total_found, 0);
  const totalMatched = scanResults.reduce((s, r) => s + r.matched_filter, 0);

  console.log(`\n${'─'.repeat(50)}`);
  console.log(`Scan complete — ${date}`);
  console.log(`${'─'.repeat(50)}`);
  console.log(`Companies scanned:   ${scanResults.length}`);
  console.log(`Total jobs found:    ${totalFound}`);
  console.log(`Matched your filter: ${totalMatched}`);
  console.log(`New (not seen):      \x1b[32m${newJobs.length}\x1b[0m`);
  console.log(`Errors:              ${errors.length > 0 ? `\x1b[31m${errors.length}\x1b[0m` : 0}`);

  if (errors.length > 0) {
    console.log(`\nErrors:`);
    for (const e of errors) {
      console.log(`  ✗ [${e.portal_type}] ${e.company}: ${e.error.slice(0, 80)}`);
    }
    console.log(`\n  → Check data/scan-log.json for full error details`);
    console.log(`  → Custom URL scraping often fails on JS-heavy pages`);
    console.log(`  → For these companies, manually add their Ashby/Lever/Greenhouse ID`);
  }

  if (newJobs.length > 0) {
    console.log(`\nNew jobs found:`);
    for (const j of newJobs) {
      console.log(`  + [${j.category}] ${j.company} — ${j.title}`);
      console.log(`    ${j.url}`);
    }
  }

  if (!isDryRun) {
    console.log(`\nOutputs:`);
    console.log(`  jobs          → data/jobs.json`);
    console.log(`  log           → data/scan-log.json`);
    console.log(`  scan-ready    → data/scan-ready-companies.json`);
    console.log(`  unscannable   → data/unscannable-companies.json`);
    console.log(`  flagged       → data/flagged.json`);
  }

  console.log(`\n  Review data/unscannable-companies.json to improve company coverage`);
}

main().catch(err => {
  console.error('Fatal:', err.message);
  process.exit(1);
});
