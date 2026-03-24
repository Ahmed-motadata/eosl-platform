const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const URL = 'https://www.extremenetworks.com/support/end-of-sale-and-end-of-support-products';
const RAW_DIR = path.join(__dirname, '../raw');

async function scrapeExtreme() {
    console.log(`Launching browser...`);
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({
        userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
    });
    const page = await context.newPage();
    
    console.log(`Navigating to ${URL}...`);
    try {
        await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 30000 });
        
        // Wait a moment for tables to render
        await page.waitForTimeout(3000);
        
        console.log("Extracting table HTML...");
        const tables = await page.locator('table').all();
        console.log(`Found ${tables.length} tables`);
        
        for (let i = 0; i < tables.length; i++) {
            const html = await tables[i].evaluate(node => node.outerHTML);
            const outFile = path.join(RAW_DIR, `extreme_raw_table_${i}.html`);
            fs.writeFileSync(outFile, html);
            console.log(`Saved ${outFile}`);
        }
        
    } catch (e) {
        console.error("Error during navigation or extraction:", e);
    } finally {
        await browser.close();
    }
}

scrapeExtreme();
