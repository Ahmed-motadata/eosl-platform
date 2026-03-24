import { NextResponse } from 'next/server';
import Database from 'better-sqlite3';

import path from 'path';
const DB_PATH = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');

export async function GET() {
    try {
        const db = new Database(DB_PATH, { readonly: true });

        // Ensure the table exists (it may not if sync has never been run)
        const tableExists = db.prepare(
            `SELECT name FROM sqlite_master WHERE type='table' AND name='sync_log'`
        ).get();

        if (!tableExists) {
            db.close();
            return NextResponse.json({ history: [] });
        }

        const rows = db.prepare(`
            SELECT
                id,
                source,
                started_at,
                finished_at,
                status,
                records_deleted,
                records_inserted,
                records_updated,
                records_preserved,
                error_message,
                triggered_by
            FROM sync_log
            ORDER BY id DESC
            LIMIT 50
        `).all();

        db.close();
        return NextResponse.json({ history: rows });
    } catch (error: any) {
        return NextResponse.json({ error: 'Failed to fetch sync history', message: error.message }, { status: 500 });
    }
}
