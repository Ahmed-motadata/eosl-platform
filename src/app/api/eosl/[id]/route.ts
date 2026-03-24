import { NextRequest, NextResponse } from 'next/server';
import Database from 'better-sqlite3';

import path from 'path';
const dbPath = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');
const getDb = () => new Database(dbPath);

interface RouteParams {
    params: Promise<{ id: string }>;
}

export async function PUT(request: NextRequest, { params }: RouteParams) {
    const db = getDb();
    try {
        const { id } = await params;
        const rowid = parseInt(id, 10);
        if (isNaN(rowid)) {
            return NextResponse.json({ error: 'Invalid ID.' }, { status: 400 });
        }

        // Check the record exists
        const existing = db.prepare('SELECT rowid FROM eosl WHERE rowid = ?').get(rowid);
        if (!existing) {
            return NextResponse.json({ error: 'Record not found.' }, { status: 404 });
        }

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

        const stmt = db.prepare(`
            UPDATE eosl
            SET vendor       = ?,
                product_id   = ?,
                version      = ?,
                asset_type   = ?,
                description  = ?,
                end_of_support = ?,
                end_of_life  = ?,
                status       = ?,
                source       = ?,
                source_type  = ?,
                notes        = ?,
                agents_affected = ?,
                is_manual_override = 1
            WHERE rowid = ?
        `);

        stmt.run(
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
            finalAgentsAffected,
            rowid
        );

        return NextResponse.json({ message: 'Record updated successfully.' });
    } catch (error: any) {
        console.error(`PUT /api/eosl/${(await params).id} error:`, error);
        return NextResponse.json({ error: 'Failed to update record.', message: error.message }, { status: 500 });
    } finally {
        db.close();
    }
}

export async function DELETE(request: NextRequest, { params }: RouteParams) {
    const db = getDb();
    try {
        const { id } = await params;
        const rowid = parseInt(id, 10);
        if (isNaN(rowid)) {
            return NextResponse.json({ error: 'Invalid ID.' }, { status: 400 });
        }

        const existing = db.prepare('SELECT rowid FROM eosl WHERE rowid = ?').get(rowid);
        if (!existing) {
            return NextResponse.json({ error: 'Record not found.' }, { status: 404 });
        }

        db.prepare('DELETE FROM eosl WHERE rowid = ?').run(rowid);

        return NextResponse.json({ message: 'Record deleted successfully.' });
    } catch (error: any) {
        console.error(`DELETE /api/eosl/${(await params).id} error:`, error);
        return NextResponse.json({ error: 'Failed to delete record.', message: error.message }, { status: 500 });
    } finally {
        db.close();
    }
}
