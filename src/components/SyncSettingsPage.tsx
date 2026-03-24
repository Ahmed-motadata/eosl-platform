'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import styles from './SyncPage.module.css';
import {
    RefreshCw,
    History,
} from 'lucide-react';
import SyncCard from './SyncCard';

export default function SyncSettingsPage() {
    const [history, setHistory] = useState<any[]>([]);
    const [historyLoading, setHistoryLoading] = useState(true);
    const [allSources, setAllSources] = useState<{ source: string, count?: number }[]>([]);

    const fetchHistory = useCallback(async () => {
        setHistoryLoading(true);
        try {
            const res = await fetch('/api/sync/history');
            if (res.ok) {
                const data = await res.json();
                setHistory(data.history ?? []);
            }
        } catch {}
        finally { setHistoryLoading(false); }
    }, []);

    const fetchOptions = useCallback(async () => {
        try {
            const res = await fetch('/api/options');
            if (res.ok) {
                const data = await res.json();
                if (data.sources) setAllSources(data.sources);
            }
        } catch {}
    }, []);

    // Load history and options on mount
    useEffect(() => { 
        fetchHistory(); 
        fetchOptions();
    }, [fetchHistory, fetchOptions]);

    return (
        <div className={styles.page}>
            <div className={styles.intro}>
                <h2 className={styles.sectionTitle}>Data Source Sync</h2>
                <p className={styles.sectionSub}>
                    Trigger live data pulls from each vendor source. Synced records are written directly into the master SQLite database.
                </p>
            </div>

            {/* ── Active Sync Integrations ─────────────────── */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                {/* 1. Cisco EOX API */}
                <SyncCard
                    vendorName="Cisco EOX API"
                    vendorDesc="Official Cisco End-of-Life API · OAuth2 · First Party"
                    logoText="Ci"
                    logoColor="#049FD9"
                    endpoint="/api/sync/cisco"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={true}
                    hasPages={true}
                    recordCountEstimate={
                        allSources.some(s => s.source.includes('Cisco'))
                            ? `${allSources.filter(s => s.source.includes('Cisco')).reduce((acc, curr) => acc + (curr.count || 0), 0).toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['🔐 OAuth2 Client Credentials', '📡 Cisco EOX REST API v5']}
                />

                {/* 2. endoflife.date API */}
                <SyncCard
                    vendorName="endoflife.date API"
                    vendorDesc="REST API aggregating OS & Software lifecycle data · Third Party"
                    logoText="eol"
                    logoColor="#8b5cf6"
                    endpoint="/api/sync/endoflife"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    recordCountEstimate={
                        allSources.find(s => s.source === 'endoflife.date API')?.count?.toLocaleString() 
                            ? `${allSources.find(s => s.source === 'endoflife.date API')?.count?.toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['🌐 Open Source Aggregator', '📡 JSON REST API']}
                />

                {/* 3. Juniper Support Portal */}
                <SyncCard
                    vendorName="Juniper Support Portal"
                    vendorDesc="Official HTML Scraping of Juniper EOSL Data · First Party"
                    logoText="Ju"
                    logoColor="#84cc16"
                    endpoint="/api/sync/juniper"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    recordCountEstimate={
                        allSources.find(s => s.source === 'Juniper Support Portal')?.count?.toLocaleString() 
                            ? `${allSources.find(s => s.source === 'Juniper Support Portal')?.count?.toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['🕸️ HTML Table Scraper', '📡 Deep Link Recursion']}
                />

                {/* 4. Aruba HPE Support Portal */}
                <SyncCard
                    vendorName="Aruba HPE Support"
                    vendorDesc="Official PDF Parsing of Aruba Hardware EoS List · First Party"
                    logoText="Ar"
                    logoColor="#f59e0b"
                    endpoint="/api/sync/aruba"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    hasUrlInput={true}
                    recordCountEstimate={
                        allSources.find(s => s.source === 'Aruba Support Portal')?.count?.toLocaleString() 
                            ? `${allSources.find(s => s.source === 'Aruba Support Portal')?.count?.toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['📄 PDF Table Parser', '📡 Master Data Sync']}
                />

                {/* 5. D-Link Support Portal */}
                <SyncCard
                    vendorName="D-Link Support"
                    vendorDesc="Multi-PDF (Support, Sale, Legacy) Scraping for D-Link · First Party"
                    logoText="Dl"
                    logoColor="#06b6d4"
                    endpoint="/api/sync/dlink"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    hasUrlInput={true}
                    recordCountEstimate={
                        allSources.some(s => s.source.includes('D-Link'))
                            ? `${allSources.filter(s => s.source.includes('D-Link')).reduce((acc, curr) => acc + (curr.count || 0), 0).toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['📄 Triple PDF Parser', '🔧 Legacy Excel Merge']}
                />

                {/* 6. Lenovo Support Portal */}
                <SyncCard
                    vendorName="Lenovo Support"
                    vendorDesc="Consolidated API Batches, Static Tables, and 3rd Party Lenovo Data"
                    logoText="Le"
                    logoColor="#ef4444"
                    endpoint="/api/sync/lenovo"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    recordCountEstimate={
                        allSources.some(s => s.source.includes('Lenovo'))
                            ? `${allSources.filter(s => s.source.includes('Lenovo')).reduce((acc, curr) => acc + (curr.count || 0), 0).toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['🚀 API Consolidator', '📦 Batch Merge']}
                />

                {/* 7. Check Point Support Portal */}
                <SyncCard
                    vendorName="Check Point Support"
                    vendorDesc="JS-rendered Check Point Lifecycle Policy Scraper · First Party"
                    logoText="Cp"
                    logoColor="#f97316"
                    endpoint="/api/sync/checkpoint"
                    onHistoryUpdate={fetchHistory}
                    hasDateRange={false}
                    hasPages={false}
                    recordCountEstimate={
                        allSources.some(s => s.source.includes('Check Point'))
                            ? `${allSources.filter(s => s.source.includes('Check Point')).reduce((acc, curr) => acc + (curr.count || 0), 0).toLocaleString()} live records`
                            : 'Fetching...'
                    }
                    metaTags={['🎭 Playwright Scraper', '📋 Table Normalizer']}
                />
            </div>

            {/* ── Sync History ────────────────────────── */}
            <div className={styles.historySection}>
                <div className={styles.historyHeader}>
                    <span className={styles.historyTitle}><History size={15} /> Sync History</span>
                    <button className={styles.historyRefreshBtn} onClick={fetchHistory} disabled={historyLoading}>
                        <RefreshCw size={13} style={historyLoading ? { animation: 'spin 1s linear infinite' } : undefined} />
                        Refresh
                    </button>
                </div>

                {historyLoading && history.length === 0 ? (
                    <div className={styles.historyEmpty}>Loading…</div>
                ) : history.length === 0 ? (
                    <div className={styles.historyEmpty}>No sync runs yet. Click &ldquo;Run Sync&rdquo; to get started.</div>
                ) : (
                    <table className={styles.historyTable}>
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Source</th>
                                <th>Started</th>
                                <th>Duration</th>
                                <th>Inserted</th>
                                <th>Updated</th>
                                <th>Preserved</th>
                                <th>Total Records</th>
                                <th>Status</th>
                                <th>Notes</th>
                            </tr>
                        </thead>
                        <tbody>
                            {history.map((run: any) => {
                                const start = new Date(run.started_at);
                                const end   = run.finished_at ? new Date(run.finished_at) : null;
                                const durSecs = end ? Math.round((end.getTime() - start.getTime()) / 1000) : null;
                                const durStr  = durSecs !== null
                                    ? `${Math.floor(durSecs / 60)}m ${durSecs % 60}s`
                                    : '—';
                                
                                const totalRecords = (run.records_inserted ?? 0) + (run.records_updated ?? 0) + (run.records_preserved ?? 0);

                                return (
                                    <tr key={run.id}>
                                        <td className={styles.historyId}>#{run.id}</td>
                                        <td>{run.source}</td>
                                        <td className={styles.historyDate}>
                                            {start.toLocaleDateString()} {start.toLocaleTimeString()}
                                        </td>
                                        <td>{durStr}</td>
                                        <td className={styles.historyNum} style={{color:'#16a34a'}}>{run.records_inserted ?? 0}</td>
                                        <td className={styles.historyNum} style={{color:'#0081c7'}}>{run.records_updated  ?? 0}</td>
                                        <td className={styles.historyNum} style={{color:'#64748b'}}>{run.records_preserved ?? 0}</td>
                                        <td className={styles.historyNum} style={{fontWeight: 'bold'}}>{totalRecords}</td>
                                        <td>
                                            <span className={`${styles.historyStatus} ${
                                                run.status === 'done'    ? styles.historyDone :
                                                run.status === 'error'   ? styles.historyError :
                                                run.status === 'running' ? styles.historyRunning :
                                                styles.historyRunning
                                            }`}>
                                                {run.status}
                                            </span>
                                        </td>
                                        <td className={styles.historyNote}>{run.error_message || '—'}</td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                )}
            </div>
        </div>
    );
}
