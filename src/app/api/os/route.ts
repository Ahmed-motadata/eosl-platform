import { NextRequest, NextResponse } from 'next/server';
import Database from 'better-sqlite3';
import path from 'path';

// Using absolute path as requested, but safely resolving it so Node understands
const dbPath = path.join(process.cwd(), 'EOSL_data/processed/eosl_master.sqlite');
const db = new Database(dbPath, { readonly: true });

export async function GET(request: NextRequest) {
    try {
        const searchParams = request.nextUrl.searchParams;
        const page = parseInt(searchParams.get('page') || '1', 10);
        const limit = parseInt(searchParams.get('limit') || '10', 10);
        const search = searchParams.get('search') || '';
        const statusFilter = searchParams.get('status') || 'All';
        const vendorFilter = searchParams.get('vendor') || 'All';
        const assetTypeFilter = searchParams.get('assetType') || 'All';
        const sourceFilter = searchParams.get('source') || 'All';
        const sourceTypeFilter = searchParams.get('sourceType') || 'All';

        const offset = (page - 1) * limit;

        let whereClause = '1=1';
        const queryParams: any[] = [];

        if (search) {
            whereClause += ` AND (vendor LIKE ? OR asset_type LIKE ? OR description LIKE ? OR product_id LIKE ? OR version LIKE ? OR notes LIKE ?)`;
            const likeSearch = `%${search}%`;
            queryParams.push(likeSearch, likeSearch, likeSearch, likeSearch, likeSearch, likeSearch);
        }

        if (statusFilter !== 'All') {
            whereClause += ` AND status = ?`;
            queryParams.push(statusFilter);
        }

        if (vendorFilter !== 'All') {
            whereClause += ` AND vendor = ?`;
            queryParams.push(vendorFilter);
        }

        if (assetTypeFilter !== 'All') {
            whereClause += ` AND asset_type = ?`;
            queryParams.push(assetTypeFilter);
        }

        if (sourceFilter !== 'All') {
            whereClause += ` AND source = ?`;
            queryParams.push(sourceFilter);
        }

        if (sourceTypeFilter !== 'All') {
            whereClause += ` AND source_type = ?`;
            queryParams.push(sourceTypeFilter);
        }

        // Count query
        const countQuery = `SELECT COUNT(*) as total FROM eosl WHERE ${whereClause}`;
        const countStmt = db.prepare(countQuery);
        const totalResult = countStmt.get(...queryParams) as { total: number };
        const total = totalResult.total;

        // Data query
        const queryStr = `SELECT rowid as id, vendor, product_id, asset_type as assetType, description as osName, 
                          version, end_of_support as eos, end_of_life as eol, status, source, source_type as sourceType,
                          is_manual_override, agents_affected as agentsAffected, notes 
                          FROM eosl 
                          WHERE ${whereClause} 
                          ORDER BY eos ASC LIMIT ? OFFSET ?`;
        
        queryParams.push(limit, offset);

        const stmt = db.prepare(queryStr);
        const data = stmt.all(...queryParams);

        return NextResponse.json({
            data,
            total,
            page,
            limit
        });

    } catch (error: any) {
        console.error('API Error:', error);
        return NextResponse.json({ error: 'Failed to fetch data', message: error.message }, { status: 500 });
    }
}
