'use client';

import { useState, useRef, useEffect } from 'react';
import styles from './SyncPage.module.css';
import { RefreshCw, CheckCircle2, XCircle, Loader2, ChevronDown, ChevronUp, Terminal, Clock, Wifi, StopCircle } from 'lucide-react';

export type SyncStatus = 'idle' | 'running' | 'done' | 'error' | 'aborted';

interface SyncConfig {
    startDate: string;
    endDate: string;
    pages: string;
    url?: string;
}

const statusMeta: Record<SyncStatus, { label: string; color: string; Icon: any }> = {
    idle:    { label: 'Ready',   color: '#64748b', Icon: Wifi },
    running: { label: 'Syncing', color: '#0081c7', Icon: Loader2 },
    done:    { label: 'Success', color: '#16a34a', Icon: CheckCircle2 },
    error:   { label: 'Failed',  color: '#dc2626', Icon: XCircle },
    aborted: { label: 'Aborted', color: '#d97706', Icon: StopCircle },
};

interface SyncCardProps {
    vendorName: string;
    vendorDesc: string;
    logoText: string;
    logoColor: string;
    endpoint: string; // e.g. '/api/sync/cisco'
    onHistoryUpdate: () => void;
    hasDateRange?: boolean;
    hasPages?: boolean;
    hasUrlInput?: boolean;
    recordCountEstimate?: string;
    metaTags?: string[];
}

export default function SyncCard({
    vendorName,
    vendorDesc,
    logoText,
    logoColor,
    endpoint,
    onHistoryUpdate,
    hasDateRange = false,
    hasPages = false,
    hasUrlInput = false,
    recordCountEstimate = '~10K records',
    metaTags = []
}: SyncCardProps) {
    const [status, setStatus] = useState<SyncStatus>('idle');
    const [config, setConfig] = useState<SyncConfig>({
        startDate: '2001-01-01',
        endDate: new Date().toISOString().slice(0, 10),
        pages: '',
        url: ''
    });
    const [logs, setLogs] = useState<string[]>([]);
    const [showLogs, setShowLogs] = useState(false);
    const [jobId, setJobId] = useState<string | null>(null);
    const [elapsedSecs, setElapsedSecs] = useState(0);
    const [showConfig, setShowConfig] = useState(false);

    const logEndRef = useRef<HTMLDivElement>(null);
    const timerRef  = useRef<ReturnType<typeof setInterval> | null>(null);
    const esRef     = useRef<EventSource | null>(null);

    useEffect(() => {
        if (showLogs) logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [logs, showLogs]);

    useEffect(() => {
        return () => {
            esRef.current?.close();
            if (timerRef.current) clearInterval(timerRef.current);
        };
    }, []);

    const startTimer = () => {
        setElapsedSecs(0);
        timerRef.current = setInterval(() => setElapsedSecs(s => s + 1), 1000);
    };

    const stopTimer = () => {
        if (timerRef.current) {
            clearInterval(timerRef.current);
            timerRef.current = null;
        }
    };

    const formatTime = (s: number) => {
        const m = Math.floor(s / 60);
        const sec = s % 60;
        return `${m}m ${sec.toString().padStart(2, '0')}s`;
    };

    const handleSync = async () => {
        if (status === 'running') return;

        setStatus('running');
        setLogs([]);
        setShowLogs(true);
        setJobId(null);
        startTimer();

        try {
            const body: Record<string, any> = {};
            if (hasDateRange) {
                body.startDate = config.startDate;
                body.endDate = config.endDate;
            }
            if (hasPages && config.pages) {
                body.pages = parseInt(config.pages, 10);
            }
            if (hasUrlInput && config.url) {
                body.url = config.url;
            }

            const res = await fetch(endpoint, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body),
            });

            if (!res.ok) throw new Error(`Server returned ${res.status}`);

            const { jobId: id } = await res.json();
            setJobId(id);

            const es = new EventSource(`${endpoint}/status/${id}`);
            esRef.current = es;

            es.onmessage = (event) => {
                const payload = JSON.parse(event.data);
                if (payload.line) {
                    setLogs(prev => [...prev, payload.line]);
                }
                if (payload.status) {
                    setStatus(payload.status as SyncStatus);
                    stopTimer();
                    es.close();
                    onHistoryUpdate();
                }
            };

            es.onerror = () => {
                setStatus('error');
                setLogs(prev => [...prev, '[client] SSE connection lost.']);
                stopTimer();
                es.close();
            };

        } catch (err: any) {
            setStatus('error');
            setLogs(prev => [...prev, `[client] Error: ${err.message}`]);
            stopTimer();
        }
    };

    const handleAbort = async () => {
        if (!jobId || status !== 'running') return;
        try {
            await fetch(`${endpoint}/status/${jobId}`, { method: 'DELETE' });
            setLogs(prev => [...prev, '[client] ⛔ Abort request sent…']);
        } catch (err: any) {
            setLogs(prev => [...prev, `[client] Abort failed: ${err.message}`]);
        }
    };

    const { label, color, Icon } = statusMeta[status];
    const isRunning = status === 'running';

    return (
        <div className={`${styles.card} ${status === 'error' ? styles.cardError : status === 'done' ? styles.cardDone : ''}`}>
            {/* Card Header */}
            <div className={styles.cardHeader}>
                <div className={styles.cardMeta}>
                    <div className={styles.vendorLogoWrap}>
                        <svg viewBox="0 0 48 48" fill="none" className={styles.vendorLogo}>
                            <rect width="48" height="48" rx="10" fill={logoColor} />
                            <text x="24" y="32" textAnchor="middle" fontSize="18" fontWeight="bold" fill="white" fontFamily="Arial">{logoText}</text>
                        </svg>
                    </div>
                    <div>
                        <div className={styles.vendorName}>{vendorName}</div>
                        <div className={styles.vendorDesc}>{vendorDesc}</div>
                    </div>
                </div>
                <div className={styles.cardRight}>
                    <span className={styles.statusPill} style={{ color, borderColor: color, background: `${color}12` }}>
                        <Icon size={13} style={isRunning ? { animation: 'spin 1s linear infinite' } : undefined} />
                        {label}
                    </span>

                    {/* Pages inline input */}
                    {hasPages && (
                        <div className={styles.pagesInline}>
                            <label className={styles.pagesLabel}>Pages</label>
                            <input
                                type="number"
                                min="1"
                                className={styles.pagesInput}
                                value={config.pages}
                                onChange={e => setConfig(c => ({ ...c, pages: e.target.value }))}
                                placeholder="All"
                                disabled={isRunning}
                                title="Max pages to fetch (empty = all)"
                            />
                        </div>
                    )}

                    {isRunning && (
                        <button
                            className={styles.stopBtn}
                            onClick={handleAbort}
                            title="Abort the running sync"
                        >
                            <StopCircle size={15} />
                            Stop
                        </button>
                    )}
                    <button
                        className={`${styles.syncBtn} ${isRunning ? styles.syncBtnRunning : ''}`}
                        onClick={handleSync}
                        disabled={isRunning}
                    >
                        <RefreshCw size={15} style={isRunning ? { animation: 'spin 1s linear infinite' } : undefined} />
                        {isRunning ? 'Syncing…' : 'Run Sync'}
                    </button>
                </div>
            </div>

            {/* Metadata Row */}
            <div className={styles.metaRow}>
                {metaTags.map((t, idx) => (
                    <span key={idx} className={styles.metaChip}>{t}</span>
                ))}
                <span className={styles.metaChip}>📊 {recordCountEstimate}</span>
                {isRunning && (
                    <span className={styles.metaChip} style={{ color: '#0081c7', borderColor: '#93c5fd' }}>
                        <Clock size={12} /> {formatTime(elapsedSecs)}
                    </span>
                )}
            </div>

            {/* Config Panel - date range or URL */}
            {(hasDateRange || hasUrlInput) && (
                <>
                    <div className={styles.configToggle} onClick={() => setShowConfig(s => !s)}>
                        <span>⚙️ {hasUrlInput ? 'Sync Configuration' : 'Date Range Options'}</span>
                        {showConfig ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                    </div>

                    {showConfig && (
                        <div className={styles.configPanel}>
                            <div className={styles.configGrid}>
                                {hasDateRange && (
                                    <div className={styles.configField}>
                                        <label className={styles.configLabel}>Start Date</label>
                                        <input
                                            type="date"
                                            className={styles.configInput}
                                            value={config.startDate}
                                            onChange={e => setConfig(c => ({ ...c, startDate: e.target.value }))}
                                            disabled={isRunning}
                                        />
                                    </div>
                                )}
                                {hasDateRange && (
                                    <div className={styles.configField}>
                                        <label className={styles.configLabel}>End Date</label>
                                        <input
                                            type="date"
                                            className={styles.configInput}
                                            value={config.endDate}
                                            onChange={e => setConfig(c => ({ ...c, endDate: e.target.value }))}
                                            disabled={isRunning}
                                        />
                                    </div>
                                )}

                            {hasUrlInput && (
                                <div className={styles.configField} style={{ gridColumn: 'span 2' }}>
                                    <label className={styles.configLabel}>Source PDF URL</label>
                                    <input
                                        type="url"
                                        className={styles.configInput}
                                        value={config.url}
                                        onChange={e => setConfig(c => ({ ...c, url: e.target.value }))}
                                        disabled={isRunning}
                                        placeholder="https://asp-documents.arubanetworks.com/..."
                                    />
                                </div>
                            )}
                        </div>
                        <p className={styles.configNote}>
                            {hasUrlInput 
                                ? '💡 Leave URL empty to use the default Aruba ASP list. Updating this allows fetching new announcement PDFs.'
                                : '💡 Set "Pages = 1" above for a quick connectivity test (~50 records). Full sync can take 10–30 min.'
                            }
                        </p>
                    </div>
                )}
            </>
        )}

            {/* Log Panel */}
            {(logs.length > 0 || isRunning) && (
                <div className={styles.logSection}>
                    <div className={styles.logToggle} onClick={() => setShowLogs(s => !s)}>
                        <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <Terminal size={13} /> Live Output
                            {isRunning && <span className={styles.liveDot} />}
                        </span>
                        {showLogs ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </div>

                    {showLogs && (
                        <div className={styles.logBox}>
                            {isRunning && logs.length === 0 && (
                                <span className={styles.logWait}>Waiting for output…</span>
                            )}
                            {logs.map((line, i) => (
                                <div key={i} className={`${styles.logLine} ${
                                    line.includes('❌') || line.includes('Error') ? styles.logError :
                                    line.includes('✅') ? styles.logSuccess :
                                    line.includes('⚠️') ? styles.logWarn : ''
                                }`}>
                                    {line}
                                </div>
                            ))}
                            <div ref={logEndRef} />
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}
