const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const URL = 'https://www.checkpoint.com/support-services/support-life-cycle-policy/';
const RAW_DIR = path.join(__dirname, '../raw');
const OUT_FILE = path.join(RAW_DIR, 'checkpoint_raw.json');

async function scrapeCheckPoint() {
    console.log('Launching browser...');
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
        userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    });
    const page = await context.newPage();

    console.log(`Navigating to ${URL}...`);
    try {
        await page.goto(URL, { waitUntil: 'networkidle', timeout: 60000 });
        // Extra wait for JS-rendered content
        await page.waitForTimeout(5000);

        // Expand all accordion/collapsible sections if any
        const expandButtons = await page.locator('[data-toggle="collapse"], .accordion-toggle, .collapsed, .accordion-button.collapsed').all();
        console.log(`Found ${expandButtons.length} expandable sections — expanding...`);
        for (const btn of expandButtons) {
            try { await btn.click({ timeout: 1000 }); } catch (_) {}
        }
        if (expandButtons.length > 0) await page.waitForTimeout(2000);

        console.log('Extracting all table data with section context...');

        const result = await page.evaluate(() => {
            const sections = [];

            // Walk through all h1/h2/h3/h4 headings and tables in document order
            const elements = Array.from(document.querySelectorAll('h1,h2,h3,h4,h5,table'));
            let currentSection = 'General';

            for (const el of elements) {
                if (['H1','H2','H3','H4','H5'].includes(el.tagName)) {
                    currentSection = el.innerText.trim().replace(/\s+/g, ' ');
                    continue;
                }

                if (el.tagName === 'TABLE') {
                    const rows = [];
                    const headerRow = el.querySelector('thead tr') || el.querySelector('tr');
                    let headers = [];
                    if (headerRow) {
                        headers = Array.from(headerRow.querySelectorAll('th,td')).map(c => c.innerText.trim().replace(/\s+/g, ' '));
                    }

                    const bodyRows = el.querySelectorAll('tbody tr');
                    const allRows = bodyRows.length > 0 ? bodyRows : el.querySelectorAll('tr');

                    for (const row of allRows) {
                        const cells = Array.from(row.querySelectorAll('td,th')).map(c => c.innerText.trim().replace(/\s+/g, ' '));
                        if (cells.length === 0) continue;
                        // Skip pure header rows
                        if (cells.every(c => headers.includes(c) || c === '')) continue;
                        rows.push(cells);
                    }

                    if (rows.length > 0) {
                        sections.push({
                            section: currentSection,
                            headers: headers,
                            rows: rows
                        });
                    }
                }
            }
            return sections;
        });

        console.log(`Extracted ${result.length} table sections`);
        result.forEach((s, i) => {
            console.log(`  [${i}] "${s.section}" — ${s.rows.length} rows, headers: ${s.headers.join(' | ')}`);
        });

        fs.writeFileSync(OUT_FILE, JSON.stringify(result, null, 2));
        console.log(`\nSaved raw data -> ${OUT_FILE}`);

    } catch (e) {
        console.error('Error:', e.message);
        process.exit(1);
    } finally {
        await browser.close();
    }
}

scrapeCheckPoint();
