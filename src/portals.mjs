import { fetchJson, fetchHtml } from "./fetch.mjs";
import { load as cheerioLoad } from 'cheerio';

async function scanLever(company) {
    const json = await fetchJson(company.api_url);
    if (!Array.isArray(json)) return [];
    return json.map(j => ({
        title: j.text || '',
        url: j.hostedUrl || '',
        location: j.categories?.location || '',
        team: j.categories?.team || '',
    }));
}

async function scanAshby(company) {
    const json = await fetchJson(company.api_url);
    return (json.jobs || []).map(j => ({
        title: j.title || '',
        url: j.jobUrl || '',
        location: j.location || '',
        team: j.department || '',
    }));
}

async function scanGreenhouse(company) {
    const json = await fetchJson(company.api_url);
    return (json.jobs || []).map(j => ({
        title: j.title || '',
        url: j.absolute_url || '',
        location: j.location?.name || '',
        team: j.departments?.[0]?.name || '',
    }));
}

async function scanBreezy(company) {
    // Breezy: GET /v3/company/:slug/positions?state=published
    const slug = company.url.match(/([^.]+)\.breezy\.hr/)?.[1];
    if (!slug) throw new Error('Could not extract Breezy slug');
    const json = await fetchJson(`https://api.breezy.hr/v3/company/${slug}/positions?state=published`);
    if (!Array.isArray(json)) return [];
    return json.map(j => ({
        title: j.name || '',
        url: `https://${slug}.breezy.hr/p/${j._id}`,
        location: j.location?.name || '',
        team: j.department?.name || '',
    }));
}


// ── Custom HTML scraper ───────────────────────────────────────────────
// Tries multiple common patterns used by Web3 careers pages

async function scanCustom(company) {
    const html = await fetchHtml(company.url);
    const $ = cheerioLoad(html);
    const jobs = [];
    const seen = new Set();

    function addJob(title, href) {
        title = title.trim().replace(/\s+/g, ' ');
        if (!title || title.length < 4 || title.length > 120) return;
        if (seen.has(title)) return;

        // Resolve relative URLs
        let url = href || '';
        if (url && !url.startsWith('http')) {
            try {
                url = new URL(url, company.url).href;
            } catch { url = company.url; }
        }
        if (!url) url = company.url;

        seen.add(title);
        jobs.push({ title, url, location: '', team: '' });
    }

    // Pattern 1: <a> tags that look like job listings (contain role keywords)
    $('a').each((_, el) => {
        const text = $(el).text().trim();
        const href = $(el).attr('href') || '';
        if (text.length > 8 && text.length < 120 && (
            href.includes('/job') || href.includes('/career') ||
            href.includes('/role') || href.includes('/position') ||
            href.includes('/opening') || href.includes('/vacancy')
        )) {
            addJob(text, href);
        }
    });

    // Pattern 2: Common job-list elements
    const jobSelectors = [
        '[class*="job"] a', '[class*="role"] a', '[class*="position"] a',
        '[class*="opening"] a', '[class*="career"] a', '[class*="vacancy"] a',
        '[data-job] a', 'li.job a', '.jobs-list a', '.open-roles a',
        '[class*="posting"] a', 'article a', '.listing a',
    ];
    for (const sel of jobSelectors) {
        $(sel).each((_, el) => {
            addJob($(el).text(), $(el).attr('href'));
        });
    }

    // Pattern 3: Headings near links (h2/h3 as job title with sibling/parent link)
    $('h2, h3, h4').each((_, el) => {
        const text = $(el).text().trim();
        const link = $(el).closest('a').attr('href')
            || $(el).find('a').first().attr('href')
            || $(el).next('a').attr('href')
            || $(el).parent().find('a').first().attr('href');
        if (link) addJob(text, link);
    });

    return jobs;
}


export const portalScanners = {

    ashby: scanAshby,

    lever: scanLever,

    greenhouse: scanGreenhouse,

    breezy: scanBreezy,

    custom: scanCustom,

};