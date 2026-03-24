import { NextResponse } from 'next/server';
import Database from 'better-sqlite3';

import path from 'path';
const dbPath = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');
const db = new Database(dbPath, { readonly: true });

export async function GET() {
    try {
        const vendorsStmt = db.prepare(`SELECT DISTINCT vendor FROM eosl WHERE vendor IS NOT NULL AND vendor != '' ORDER BY vendor ASC`);
        const sourcesStmt = db.prepare(`SELECT source, source_type, count(*) as count FROM eosl WHERE source IS NOT NULL AND source != '' GROUP BY source, source_type ORDER BY source ASC`);
        const sourceTypesStmt = db.prepare(`SELECT DISTINCT source_type FROM eosl WHERE source_type IS NOT NULL AND source_type != '' ORDER BY source_type ASC`);
        const assetTypesStmt = db.prepare(`SELECT DISTINCT asset_type FROM eosl WHERE asset_type IS NOT NULL AND asset_type != '' ORDER BY asset_type ASC`);
        
        const vendors = vendorsStmt.all().map((row: any) => row.vendor);
        const sourcesData = sourcesStmt.all() as { source: string, source_type: string, count: number }[];
        const sourceTypes = sourceTypesStmt.all().map((row: any) => row.source_type);
        const assetTypes = assetTypesStmt.all().map((row: any) => row.asset_type);
        
        return NextResponse.json({
            vendors: ['All', ...vendors],
            sources: sourcesData,
            sourceTypes: ['All', ...sourceTypes],
            assetTypes: ['All', ...assetTypes]
        });
    } catch (error: any) {
        return NextResponse.json({ error: 'Failed to fetch options', message: error.message }, { status: 500 });
    }
}
