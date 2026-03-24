import { NextRequest, NextResponse } from 'next/server';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';
import Database from 'better-sqlite3';

const DB_PATH = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');
const LOG_DIR = path.join(process.cwd(), 'EOSL_data/logs');
const PROC_DIR = path.join(process.cwd(), 'EOSL_data/processed');

const VENV_PYTHON = path.join(process.cwd(), 'EOSL_data/.venv/bin/python3');
const SCRAPER_PATH = path.join(process.cwd(), 'EOSL_data/scripts/scrape_checkpoint.js');
const PARSER_PATH = path.join(process.cwd(), 'EOSL_data/scripts/fetch_checkpoint_eosl.py');
const PYTHON = fs.existsSync(VENV_PYTHON) ? VENV_PYTHON : 'python3';

export const jobStore = new Map<string, {
    logPath: string;
    status: 'running' | 'done' | 'error' | 'aborted';
    child?: ReturnType<typeof spawn>;
}>();

function ensureSyncLogTable(db: Database.Database) {
    db.exec(`
        CREATE TABLE IF NOT EXISTS sync_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL DEFAULT 'running',
            records_deleted INTEGER DEFAULT 0,
            records_inserted INTEGER DEFAULT 0,
            records_updated INTEGER DEFAULT 0,
            records_preserved INTEGER DEFAULT 0,
            error_message TEXT,
            triggered_by TEXT DEFAULT 'manual'
        );
    `);
}

function parseCsv(raw: string): Record<string, string>[] {
    const lines = raw.split(/\r?\n/).filter(x => x.trim().length > 0);
    if (lines.length < 2) return [];

    const headers = lines[0].split(',').map(h => h.replace(/^"|"$/g, '').trim());
    const rows: Record<string, string>[] = [];

    for (let i = 1; i < lines.length; i++) {
        const values = lines[i].split(',');
        const row: Record<string, string> = {};
        headers.forEach((h, idx) => { 
            row[h] = (values[idx] ?? '').replace(/^"|"$/g, '').trim(); 
        });
        rows.push(row);
    }
    return rows;
}

function upsertCheckPointData(
    db: Database.Database,
    logLine: (s: string) => void
): { inserted: number; updated: number; preserved: number } {
    const pattern = /^checkpoint_eosl_processed_.*\.csv$/;
    const files = fs.readdirSync(PROC_DIR)
        .filter(f => pattern.test(f))
        .map(f => ({ f, mtime: fs.statSync(path.join(PROC_DIR, f)).mtimeMs }))
        .sort((a, b) => b.mtime - a.mtime);

    if (files.length === 0) throw new Error('No checkpoint_eosl_processed_*.csv found in processed/');

    const csvPath = path.join(PROC_DIR, files[0].f);
    logLine(`[merge] Using CSV : ${files[0].f}`);

    const raw = fs.readFileSync(csvPath, 'utf-8');
    const rows = parseCsv(raw);
    logLine(`[merge] CSV rows  : ${rows.length}`);

    const existingRows = db.prepare(
        `SELECT rowid, product_id, description, end_of_support, end_of_life, status, is_manual_override FROM eosl WHERE vendor = 'Check Point'`
    ).all() as { rowid: number; product_id: string; description: string|null; end_of_support: string|null; end_of_life: string|null; status: string|null, is_manual_override: number }[];

    const existingMap = new Map<string, typeof existingRows[0]>();
    for (const r of existingRows) {
        if (r.product_id) existingMap.set(r.product_id.trim().toUpperCase(), r);
    }

    logLine(`[merge] DB rows   : ${existingMap.size} existing Check Point records`);

    const stmtInsert = db.prepare(`
        INSERT INTO eosl
            (vendor, product_id, asset_type, description,
             end_of_support, end_of_life, status, source, source_type)
        VALUES ('Check Point', ?, 'Security Appliance', ?, ?, ?, ?, ?, 'First Party')
    `);

    const stmtUpdate = db.prepare(`
        UPDATE eosl
        SET description    = ?,
            end_of_support = ?,
            end_of_life    = ?,
            status         = ?
        WHERE rowid = ?
    `);

    const merge = db.transaction((records: Record<string, string>[]) => {
        let inserted = 0;
        let updated = 0;
        const seenIds = new Set<string>();

        for (const row of records) {
            const rawPid = (row.product_id || '').trim();
            const pidKey = rawPid.toUpperCase();
            const desc = (row.description || '').trim();
            const eos = (row.end_of_support || '').trim();
            const eol = (row.end_of_life || '').trim();
            const status = (row.status || 'unknown').toLowerCase();
            const source = (row.source || 'Check Point Lifecycle Policy').trim();

            if (!pidKey) continue;
            if (seenIds.has(pidKey)) continue;
            seenIds.add(pidKey);

            if (existingMap.has(pidKey)) {
                const old = existingMap.get(pidKey)!;
                if (old.is_manual_override) continue;
                if (
                    (old.description || '') !== desc ||
                    (old.end_of_support || '') !== eos ||
                    (old.end_of_life || '') !== eol ||
                    (old.status || '') !== status
                ) {
                    stmtUpdate.run(desc, eos, eol, status, old.rowid);
                    updated++;
                }
            } else {
                stmtInsert.run(rawPid, desc, eos, eol, status, source);
                inserted++;
            }
        }

        const preserved = Math.max(0, existingMap.size - updated);
        return { inserted, updated, preserved };
    });

    const result = merge(rows);

    logLine(`[merge] ✅ Inserted  : ${result.inserted} new records`);
    logLine(`[merge] 🔄 Updated   : ${result.updated} existing records`);
    logLine(`[merge] 🔒 Preserved : ${result.preserved} records safely maintained`);

    return result;
}

export async function POST(request: NextRequest) {
    const jobId = `checkpoint_${Date.now()}`;
    const logPath = path.join(LOG_DIR, `sync_${jobId}.log`);
    fs.mkdirSync(LOG_DIR, { recursive: true });

    const logStream = fs.createWriteStream(logPath, { flags: 'a' });
    const logLine = (s: string) => { logStream.write(s + '\n'); };

    const db = new Database(DB_PATH);
    ensureSyncLogTable(db);
    const startStmt = db.prepare(`
        INSERT INTO sync_log (source, started_at, status)
        VALUES ('Check Point Support Portal', ?, 'running')
    `);
    const logResult = startStmt.run(new Date().toISOString());
    const dbLogId = logResult.lastInsertRowid;

    const updateDBLog = (status: string, errMsg: string | null = null, counts: any = {}) => {
        db.prepare(`
            UPDATE sync_log
            SET status = ?, finished_at = ?, error_message = ?,
                records_inserted = ?, records_updated = ?, records_preserved = ?
            WHERE id = ?
        `).run(
            status,
            new Date().toISOString(),
            errMsg,
            counts.inserted || 0,
            counts.updated || 0,
            counts.preserved || 0,
            dbLogId
        );
    };

    logLine(`[sync] Check Point Job ${jobId} | logId ${dbLogId} | started ${new Date().toISOString()}`);
    logLine(`[sync] ─────────────────────────────────────────`);
    logLine(`[sync] PHASE 1: Launching Playwright to scrape JS-rendered Check Point Portal…`);

    const scraper = spawn('node', [SCRAPER_PATH], {
        env: { ...process.env, NODE_ENV: 'production' }
    });

    jobStore.set(jobId, { logPath, status: 'running', child: scraper });

    scraper.stdout.on('data', (data) => { logStream.write(data); });
    scraper.stderr.on('data', (data) => { logStream.write(data); });

    scraper.on('close', (code) => {
        if (code !== 0) {
            logLine(`[sync] ❌ PHASE 1 failed. Exit code ${code}.`);
            updateDBLog('error', `Playwright scraper failed with code ${code}`);
            jobStore.set(jobId, { logPath, status: 'error' });
            logStream.end();
            return;
        }

        logLine(`[sync] ✅ PHASE 1 complete. JSON data acquired.`);
        logLine(`[sync] ─────────────────────────────────────────`);
        logLine(`[sync] PHASE 2: Normalizing JSON data via Check Point parser…`);

        const parser = spawn(PYTHON, [PARSER_PATH], {
            env: { ...process.env, PYTHONUNBUFFERED: '1' }
        });

        parser.stdout.on('data', (data) => { logStream.write(data); });
        parser.stderr.on('data', (data) => { logStream.write(data); });

        parser.on('close', (pCode) => {
            if (pCode !== 0) {
                logLine(`[sync] ❌ PHASE 2 failed. Exit code ${pCode}.`);
                updateDBLog('error', `Python parser failed with code ${pCode}`);
                jobStore.set(jobId, { logPath, status: 'error' });
                logStream.end();
                return;
            }

            logLine(`[sync] ✅ PHASE 2 complete. CSV generated.`);
            logLine(`[sync] ─────────────────────────────────────────`);
            logLine(`[sync] PHASE 3: Upserting Check Point records into master DB…`);

            try {
                const counts = upsertCheckPointData(db, logLine);
                updateDBLog('done', null, counts);
                logLine(`[sync] ✅ Sync complete!`);
                jobStore.set(jobId, { logPath, status: 'done' });
            } catch (err: any) {
                logLine(`[sync] ❌ PHASE 3 failed: ${err.message}`);
                updateDBLog('error', err.message);
                jobStore.set(jobId, { logPath, status: 'error' });
            } finally {
                logStream.end();
                db.close();
            }
        });
    });

    return NextResponse.json({ message: 'Sync started', jobId });
}
