import { readFileSync } from 'fs';
import { PROFILE_PATH } from './constants.mjs';

export function loadProfile() {
    return JSON.parse(
        readFileSync(PROFILE_PATH, 'utf-8')
    );
}

export function matchJob(job, profile) {
    let score = 0;
    const reasons = [];

    const text = `
    ${job.title}
    ${job.team || ''}
    ${job.description || ''}
  `.toLowerCase();

    // negative filter
    for (const keyword of profile.excluded_keywords) {
        if (text.includes(keyword)) {
            return {
                matched: false,
                score: 0,
                reasons: [`excluded:${keyword}`],
            };
        }
    }

    // title scoring
    for (const keyword of profile.preferred_titles) {
        if (text.includes(keyword)) {
            score += profile.weights.title;
            reasons.push(`title:${keyword}`);
        }
    }

    // skill scoring
    for (const skill of profile.preferred_skills) {
        if (text.includes(skill)) {
            score += profile.weights.skills;
            reasons.push(`skill:${skill}`);
        }
    }

    return {
        matched: score >= 5,
        score,
        reasons,
    };
}