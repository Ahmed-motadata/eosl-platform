import { NextRequest, NextResponse } from 'next/server';
import Database from 'better-sqlite3';

import path from 'path';
const dbPath = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');

// Write-enabled DB instance (NOT readonly)
const getDb = () => new Database(dbPath);

export async function POST(request: NextRequest) {
    const db = getDb();
    try {
        const body = await request.json();
        const {
            vendor,
            product_id,
            version,
            asset_type,
            description,
            end_of_support,
            end_of_life,
            status,
            source,
            source_type,
            notes,
            agentsAffected,
            agents_affected,
        } = body;
        
        const finalAgentsAffected = agentsAffected ?? agents_affected ?? 0;

        if (!vendor || !description) {
            return NextResponse.json(
                { error: 'Missing required fields: vendor and description are required.' },
                { status: 400 }
            );
        }

        const stmt = db.prepare(`
            INSERT INTO eosl (vendor, product_id, version, asset_type, description, end_of_support, end_of_life, status, source, source_type, notes, agents_affected, is_manual_override)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        `);

        const result = stmt.run(
            vendor ?? '',
            product_id ?? '',
            version ?? '',
            asset_type ?? 'Hardware',
            description ?? '',
            end_of_support ?? '',
            end_of_life ?? '',
            status ?? 'active',
            source ?? 'Manual Entry',
            source_type ?? 'First Party',
            notes ?? '',
            finalAgentsAffected
        );

        return NextResponse.json({ id: result.lastInsertRowid, message: 'Record created successfully.' }, { status: 201 });
    } catch (error: any) {
        console.error('POST /api/eosl error:', error);
        return NextResponse.json({ error: 'Failed to create record.', message: error.message }, { status: 500 });
    } finally {
        db.close();
    }
}
