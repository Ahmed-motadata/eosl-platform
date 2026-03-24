import { NextResponse } from 'next/server';
import Database from 'better-sqlite3';

import path from 'path';
const dbPath = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');
const db = new Database(dbPath, { readonly: true });

export async function GET() {
    try {
        const activeStmt = db.prepare(`SELECT COUNT(*) as count FROM eosl WHERE status = 'active'`);
        const expiringStmt = db.prepare(`SELECT COUNT(*) as count FROM eosl WHERE status = 'expiring'`);
        const expiredStmt = db.prepare(`SELECT COUNT(*) as count FROM eosl WHERE status = 'expired'`);
        
        // Sum total agents affected - maybe mock this for now or sum a hardcoded value per record
        const totalRowsStmt = db.prepare(`SELECT COUNT(*) as count FROM eosl`);
        const totalRows = (totalRowsStmt.get() as any).count;
        
        return NextResponse.json({
            active: (activeStmt.get() as any).count,
            expiring: (expiringStmt.get() as any).count,
            expired: (expiredStmt.get() as any).count,
            totalAgents: 0 // Mocked for now, needs real agent table integration
        });
    } catch (error: any) {
        return NextResponse.json({ error: 'Failed to fetch stats', message: error.message }, { status: 500 });
    }
}
