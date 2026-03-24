import { NextRequest, NextResponse } from 'next/server';
import { spawn } from 'child_process';
import fs from 'fs';
import path from 'path';
import Database from 'better-sqlite3';

const SCRIPT_PATH  = path.join(process.cwd(), 'EOSL_data/scripts/fetch_cisco_eox.py');
const VENV_PYTHON  = path.join(process.cwd(), 'EOSL_data/.venv/bin/python3');
const PROC_DIR     = path.join(process.cwd(), 'EOSL_data/processed');
const LOG_DIR      = path.join(process.cwd(), 'EOSL_data/logs');
const DB_PATH      = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');

const PYTHON = fs.existsSync(VENV_PYTHON) ? VENV_PYTHON : 'python3';
const SOURCE_NAME = 'Cisco EOX API';

import { ChildProcess } from 'child_process';

// Shared in-memory job store (keyed by jobId)
export const jobStore = new Map<string, {
    logPath: string;
    status: 'running' | 'done' | 'error' | 'aborted';
    logId?: number;
    child?: ChildProcess;
}>();

// ─── Helpers ────────────────────────────────────────────────────────────────

function ensureSyncLogTable(db: Database.Database) {
    db.exec(`
        CREATE TABLE IF NOT EXISTS sync_log (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            source           TEXT    NOT NULL,
            started_at       TEXT    NOT NULL,
            finished_at      TEXT,
            status           TEXT    NOT NULL DEFAULT 'running',
            records_deleted  INTEGER DEFAULT 0,
            records_inserted INTEGER DEFAULT 0,
            error_message    TEXT,
            triggered_by     TEXT    DEFAULT 'manual'
        )
    `);
}

function createSyncLogEntry(db: Database.Database, source: string): number {
    ensureSyncLogTable(db);
    const result = db.prepare(`
        INSERT INTO sync_log (source, started_at, status, triggered_by)
        VALUES (?, ?, 'running', 'manual')
    `).run(source, new Date().toISOString());
    return result.lastInsertRowid as number;
}

function updateSyncLog(
    db: Database.Database,
    logId: number,
    status: 'done' | 'error',
    inserted: number,
    updated: number,
    preserved: number,
    errorMsg?: string
) {
    // Ensure schema has the extra columns (added via ALTER if missing)
    try { db.exec(`ALTER TABLE sync_log ADD COLUMN records_updated  INTEGER DEFAULT 0`); } catch {}
    try { db.exec(`ALTER TABLE sync_log ADD COLUMN records_preserved INTEGER DEFAULT 0`); } catch {}

    db.prepare(`
        UPDATE sync_log
        SET status             = ?,
            finished_at        = ?,
            records_deleted    = 0,
            records_inserted   = ?,
            records_updated    = ?,
            records_preserved  = ?,
            error_message      = ?
        WHERE id = ?
    `).run(status, new Date().toISOString(), inserted, updated, preserved, errorMsg ?? null, logId);
}

/**
 * Minimal CSV parser — handles quoted fields with embedded commas.
 */
function parseCsv(raw: string): Record<string, string>[] {
    const lines = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
    if (lines.length < 2) return [];
    const headers = lines[0].split(',').map(h => h.replace(/^"|"$/g, '').trim());
    const rows: Record<string, string>[] = [];
    for (let i = 1; i < lines.length; i++) {
        const line = lines[i].trim();
        if (!line) continue;
        const values: string[] = [];
        let inQuote = false;
        let cur = '';
        for (const ch of line) {
            if (ch === '"') { inQuote = !inQuote; }
            else if (ch === ',' && !inQuote) { values.push(cur); cur = ''; }
            else { cur += ch; }
        }
        values.push(cur);
        const row: Record<string, string> = {};
        headers.forEach((h, idx) => { row[h] = (values[idx] ?? '').replace(/^"|"$/g, '').trim(); });
        rows.push(row);
    }
    return rows;
}

/**
/**
 * Resolve lifecycle status from a date string.
 */
function resolveStatus(raw: string, fallback: string): string {
    if (['active', 'expiring', 'expired'].includes(fallback)) return fallback;
    if (!raw) return 'unknown';
    const dt = new Date(raw);
    if (isNaN(dt.getTime())) return 'unknown';
    const days = (dt.getTime() - Date.now()) / 86400000;
    return days < 0 ? 'expired' : days <= 365 ? 'expiring' : 'active';
}

/**
 * Merge Cisco CSV records into the SQLite DB.
 *
 * Strategy (3-way merge by product_id):
 *  - product_id in BOTH old DB + new CSV  → UPDATE (refresh dates/status)
 *  - product_id only in new CSV           → INSERT
 *  - product_id only in old DB            → PRESERVE (keep untouched)
 *
 * We never silently delete records that are absent from a particular sync run,
 * because a partial fetch (e.g. 1 page) or date-range limit would otherwise
 * wipe data that is still valid.
 */
function upsertCiscoData(
    db: Database.Database,
    logLine: (s: string) => void
): { inserted: number; updated: number; preserved: number } {
    const pattern = /^cisco_eox_processed_.*\.csv$/;
    const files = fs.readdirSync(PROC_DIR)
        .filter(f => pattern.test(f))
        .map(f => ({ f, mtime: fs.statSync(path.join(PROC_DIR, f)).mtimeMs }))
        .sort((a, b) => b.mtime - a.mtime);

    if (files.length === 0) throw new Error('No cisco_eox_processed_*.csv found in processed/');

    const csvPath = path.join(PROC_DIR, files[0].f);
    logLine(`[merge] Using CSV : ${files[0].f}`);

    const raw  = fs.readFileSync(csvPath, 'utf-8');
    const rows = parseCsv(raw);
    logLine(`[merge] CSV rows  : ${rows.length}`);

    // ── Load existing Cisco product_ids from DB ──────────────────────────────
    const existingRows = db.prepare(
        `SELECT rowid, product_id, description, end_of_support, end_of_life, status, is_manual_override FROM eosl WHERE source = 'Cisco EOX API'`
    ).all() as { rowid: number; product_id: string; description: string|null; end_of_support: string|null; end_of_life: string|null; status: string|null; is_manual_override: number }[];

    const existingMap = new Map<string, { rowid: number; description: string|null; end_of_support: string|null; end_of_life: string|null; status: string|null; is_manual_override: number }>();
    for (const r of existingRows) {
        if (r.product_id) existingMap.set(r.product_id.trim().toUpperCase(), r);
    }

    logLine(`[merge] DB rows   : ${existingMap.size} existing Cisco records`);

    // ── Prepared statements ──────────────────────────────────────────────────
    const stmtInsert = db.prepare(`
        INSERT INTO eosl
            (vendor, product_id, asset_type, description,
             end_of_support, end_of_life, status, source, source_type)
        VALUES ('Cisco', ?, 'Network Device', ?, ?, ?, ?, 'Cisco EOX API', 'First Party')
    `);

    const stmtUpdate = db.prepare(`
        UPDATE eosl
        SET description    = ?,
            end_of_support = ?,
            end_of_life    = ?,
            status         = ?
        WHERE rowid = ?
    `);

    // ── Run merge inside a single transaction ────────────────────────────────
    const merge = db.transaction((records: Record<string, string>[]) => {
        let inserted  = 0;
        let updated   = 0;
        let preserved = 0;
        const seenIds = new Set<string>();

        for (const row of records) {
            const rawPid = (row.product_id || '').trim();
            const pidKey = rawPid.toUpperCase();
            const desc   = (row.description || '').trim();
            const eos    = (row.end_of_sw_maintenance || row.end_of_support || '').trim();
            const eol    = (row.last_date_of_support  || row.end_of_life    || '').trim();
            const status = resolveStatus(eol, row.status || '');

            if (!pidKey) continue;

            // Prevent trying to INSERT/UPDATE the same product twice if the CSV has duplicates
            if (seenIds.has(pidKey)) continue;
            seenIds.add(pidKey);

            if (existingMap.has(pidKey)) {
                const old = existingMap.get(pidKey)!;

                // PROTECT manually overridden records
                if (old.is_manual_override) {
                    preserved++;
                    continue;
                }

                // Only UPDATE if the data actually changed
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
                // INSERT new record (preserve original case)
                stmtInsert.run(rawPid, desc, eos, eol, status);
                inserted++;
            }
        }

        // Records in DB but not in this sync → preserved (not touched)
        const totalPreserved = existingMap.size - updated;

        return { inserted, updated, preserved: totalPreserved };
    });

    const result = merge(rows);

    logLine(`[merge] ✅ Inserted  : ${result.inserted} new records`);
    logLine(`[merge] 🔄 Updated   : ${result.updated} existing records`);
    logLine(`[merge] 🔒 Preserved : ${result.preserved} records not in this sync (kept safely)`);

    return result;
}

// ─── POST handler ────────────────────────────────────────────────────────────

export async function POST(request: NextRequest) {
    const body = await request.json().catch(() => ({}));
    const startDate = (body.startDate as string) || '2001-01-01';
    const endDate   = (body.endDate   as string) || new Date().toISOString().slice(0, 10);
    const pages     = body.pages as number | undefined;

    const jobId   = `cisco_${Date.now()}`;
    const logPath = path.join(LOG_DIR, `sync_${jobId}.log`);
    fs.mkdirSync(LOG_DIR, { recursive: true });

    const logStream = fs.createWriteStream(logPath, { flags: 'a' });
    const logLine   = (s: string) => { logStream.write(s + '\n'); };

    // Create sync_log entry
    const db = new Database(DB_PATH);
    ensureSyncLogTable(db);
    const logId = createSyncLogEntry(db, SOURCE_NAME);
    db.close();

    jobStore.set(jobId, { logPath, status: 'running', logId });

    logLine(`[sync] Job ${jobId} | logId ${logId} | started ${new Date().toISOString()}`);
    logLine(`[sync] Date range: ${startDate} → ${endDate}  |  pages: ${pages ?? 'all'}`);
    logLine(`[sync] ─────────────────────────────────────────`);
    logLine(`[sync] PHASE 1: Fetching data from Cisco EOX API…`);

    const args: string[] = [SCRIPT_PATH, '--start', startDate, '--end', endDate];
    if (pages) args.push('--pages', String(pages));

    const child = spawn(PYTHON, args, {
        env: { ...process.env, PYTHONUNBUFFERED: '1' },
    });

    // Store child process so it can be aborted
    jobStore.set(jobId, { logPath, status: 'running', logId, child });

    child.stdout.on('data', (chunk: Buffer) => logStream.write(chunk));
    child.stderr.on('data', (chunk: Buffer) => logStream.write(chunk));

    child.on('close', (code, signal) => {
        // Clear child ref — process is gone
        const job = jobStore.get(jobId);
        if (job) jobStore.set(jobId, { ...job, child: undefined });

        const wasAborted = signal === 'SIGTERM' || job?.status === 'aborted';
        if (wasAborted) {
            logLine(`\n[sync] ⛔ Sync aborted by user (signal: ${signal}).`);
            logStream.end();
            const dbA = new Database(DB_PATH);
            updateSyncLog(dbA, logId, 'error', 0, 0, 0, 'Aborted by user');
            dbA.close();
            jobStore.set(jobId, { logPath, status: 'aborted', logId });
            return;
        }

        if (code !== 0) {
            logLine(`\n[sync] ❌ Python script exited with code ${code}. Aborting upsert.`);
            logStream.end();

            const db2 = new Database(DB_PATH);
            updateSyncLog(db2, logId, 'error', 0, 0, 0, `Python script exited with code ${code}`);
            db2.close();

            jobStore.set(jobId, { logPath, status: 'error', logId });
            return;
        }

        logLine(`\n[sync] ✅ PHASE 1 complete. Python script exited cleanly.`);
        logLine(`[sync] ─────────────────────────────────────────`);
        logLine(`[sync] PHASE 2: Upserting CSV into SQLite…`);

        try {
            const db3 = new Database(DB_PATH);
            const { inserted, updated, preserved } = upsertCiscoData(db3, logLine);
            updateSyncLog(db3, logId, 'done', inserted, updated, preserved);
            db3.close();

            logLine(`[sync] ─────────────────────────────────────────`);
            logLine(`[sync] ✅ Sync complete!`);
            logLine(`[sync]    ${inserted} new records inserted`);
            logLine(`[sync]    ${updated} existing records updated`);
            logLine(`[sync]    ${preserved} records preserved (not in this sync batch)`);
            logLine(`[sync] Finished at ${new Date().toISOString()}`);
            logStream.end();

            jobStore.set(jobId, { logPath, status: 'done', logId });
        } catch (err: any) {
            logLine(`[sync] ❌ Merge failed: ${err.message}`);
            logStream.end();

            const db4 = new Database(DB_PATH);
            updateSyncLog(db4, logId, 'error', 0, 0, 0, `Merge failed: ${err.message}`);
            db4.close();

            jobStore.set(jobId, { logPath, status: 'error', logId });
        }
    });

    return NextResponse.json({ jobId, logPath, message: 'Cisco EOX sync started.' }, { status: 202 });
}
