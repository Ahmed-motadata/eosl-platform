'use client';

import { useState, useEffect, useMemo, useCallback } from 'react';
import { Search, Filter, Plus, Edit2, Trash2, ChevronDown, X, Save, ShieldCheck, Clock, AlertTriangle, Server, Loader2, CheckCircle2, Lock } from 'lucide-react';
import { EOSLDefinition, EOSLStatus } from '@/lib/eoslData';
import Pagination from '@/components/Pagination';
import styles from './EOSLManagementPage.module.css';

const VENDOR_ICONS: Record<string, string> = {
    Microsoft: '🪟',
    Apple: '🍎',
    Canonical: '🐧',
    'Red Hat': '🎩',
    Cisco: '☁️',
    HP: '💻',
    Lenovo: '🖥️',
    'D-Link': '🌐',
    'Aruba': '🏝️',
    'HPE Aruba Networking': '🏝️',
    'HPE': '💻',
    'Extreme Networks': '🌩️',
    'Huawei': '🔴',
    'Juniper': '🌿'
};

const StatusBadge = ({ status }: { status: EOSLStatus }) => {
    const config = {
        active: { label: 'Active', className: styles.badgeActive },
        expiring: { label: 'Expiring', className: styles.badgeExpiring },
        expired: { label: 'Expired', className: styles.badgeExpired },
        unknown: { label: 'Unknown', className: styles.badgeExpiring },
    };
    const mappedStatus = config[status] ? status : 'unknown';
    const { label, className } = config[mappedStatus];
    return <span className={`${styles.badge} ${className}`}>{label}</span>;
};

interface AddEditModalProps {
    definition?: EOSLDefinition;
    availableVendors: string[];
    onClose: () => void;
    onSave: (def: EOSLDefinition) => void;
    isSaving?: boolean;
}

const AddEditModal = ({ definition, availableVendors, onClose, onSave, isSaving }: AddEditModalProps) => {
    const isEdit = !!definition;
    const [form, setForm] = useState<Partial<EOSLDefinition>>(
        definition ?? {
            assetType: 'Hardware',
            vendor: 'Cisco',
            status: 'active',
            agentsAffected: 0,
            source: 'Manual Entry',
            sourceType: 'First Party',
        }
    );
    const [errors, setErrors] = useState<Record<string, string>>({});

    const validate = () => {
        const e: Record<string, string> = {};
        if (!form.osName?.trim()) e.osName = 'Product Name is required';
        if (!form.eos?.trim()) e.eos = 'End of Support date is required';
        if (!form.eol?.trim()) e.eol = 'End of Life date is required';
        setErrors(e);
        return Object.keys(e).length === 0;
    };

    const handleSave = () => {
        if (!validate()) return;
        onSave({
            id: definition?.id ?? '',
            product_id: form.product_id ?? '',
            assetType: form.assetType ?? 'Hardware',
            osName: form.osName ?? '',
            vendor: form.vendor ?? 'Cisco',
            version: form.version ?? '',
            eos: form.eos ?? '',
            eol: form.eol ?? '',
            status: form.status ?? 'active',
            agentsAffected: form.agentsAffected ?? 0,
            notes: form.notes,
            source: form.source ?? 'Manual Entry',
            sourceType: form.sourceType ?? 'First Party',
        });
    };

    return (
        <div className={styles.modalOverlay} onClick={onClose}>
            <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
                <div className={styles.modalHeader}>
                    <h2 className={styles.modalTitle}>{isEdit ? 'Edit EOSL Definition' : 'Add EOSL Definition'}</h2>
                    <button className={styles.modalClose} onClick={onClose}><X size={18} /></button>
                </div>

                <div className={styles.modalBody}>
                    <div className={styles.formGrid}>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Asset Type</label>
                            <select className={styles.select} value={form.assetType} onChange={e => setForm(f => ({ ...f, assetType: e.target.value }))}>
                                {['Software', 'Hardware', 'Driver', 'OS', 'Network Device', 'Server'].map(f => <option key={f}>{f}</option>)}
                            </select>
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Vendor</label>
                            <select className={styles.select} value={form.vendor} onChange={e => setForm(f => ({ ...f, vendor: e.target.value }))}>
                                {availableVendors.filter(v => v !== 'All').map(v => <option key={v}>{v}</option>)}
                            </select>
                        </div>
                        <div className={`${styles.formGroup} ${styles.fullWidth}`}>
                            <label className={styles.label}>Product Name *</label>
                            <input
                                className={`${styles.input} ${errors.osName ? styles.inputError : ''}`}
                                value={form.osName ?? ''}
                                onChange={e => { setForm(f => ({ ...f, osName: e.target.value })); setErrors(ev => ({...ev, osName: ''})); }}
                                placeholder="e.g. Cisco Catalyst 9300"
                            />
                            {errors.osName && <span className={styles.fieldError}>{errors.osName}</span>}
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Product ID / SKU</label>
                            <input
                                className={styles.input}
                                value={form.product_id ?? ''}
                                onChange={e => setForm(f => ({ ...f, product_id: e.target.value }))}
                                placeholder="e.g. C9300-48P"
                            />
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Version / Build</label>
                            <input className={styles.input} value={form.version ?? ''} onChange={e => setForm(f => ({ ...f, version: e.target.value }))} placeholder="e.g. 23H2" />
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Status</label>
                            <select className={styles.select} value={form.status} onChange={e => setForm(f => ({ ...f, status: e.target.value as EOSLStatus }))}>
                                <option value="active">Active</option>
                                <option value="expiring">Expiring</option>
                                <option value="expired">Expired</option>
                            </select>
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>End of Support Date *</label>
                            <input
                                className={`${styles.input} ${errors.eos ? styles.inputError : ''}`}
                                value={form.eos ?? ''}
                                onChange={e => { setForm(f => ({ ...f, eos: e.target.value })); setErrors(ev => ({...ev, eos: ''})); }}
                                placeholder="e.g. 2025-10-14"
                            />
                            {errors.eos && <span className={styles.fieldError}>{errors.eos}</span>}
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>End of Life Date *</label>
                            <input
                                className={`${styles.input} ${errors.eol ? styles.inputError : ''}`}
                                value={form.eol ?? ''}
                                onChange={e => { setForm(f => ({ ...f, eol: e.target.value })); setErrors(ev => ({...ev, eol: ''})); }}
                                placeholder="e.g. 2025-10-14"
                            />
                            {errors.eol && <span className={styles.fieldError}>{errors.eol}</span>}
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Source</label>
                            <input className={styles.input} value={form.source ?? ''} onChange={e => setForm(f => ({ ...f, source: e.target.value }))} placeholder="e.g. Manual Entry" />
                        </div>
                        <div className={styles.formGroup}>
                            <label className={styles.label}>Source Type</label>
                            <select className={styles.select} value={form.sourceType ?? 'First Party'} onChange={e => setForm(f => ({ ...f, sourceType: e.target.value }))}>
                                <option value="First Party">First Party</option>
                                <option value="Third Party">Third Party</option>
                            </select>
                        </div>
                        <div className={`${styles.formGroup} ${styles.fullWidth}`}>
                            <label className={styles.label}>Notes</label>
                            <textarea className={styles.textarea} value={form.notes ?? ''} onChange={e => setForm(f => ({ ...f, notes: e.target.value }))} placeholder="Optional notes about this definition..." />
                        </div>
                    </div>
                </div>

                <div className={styles.modalFooter}>
                    <button className={styles.cancelBtn} onClick={onClose} disabled={isSaving}>Cancel</button>
                    <button className={styles.saveBtn} onClick={handleSave} disabled={isSaving}>
                        {isSaving ? <Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> : <Save size={16} />}
                        {' '}{isEdit ? 'Save Changes' : 'Add Definition'}
                    </button>
                </div>
            </div>
        </div>
    );
};

export default function EOSLManagementPage() {
    const [definitions, setDefinitions] = useState<EOSLDefinition[]>([]);
    const [totalItems, setTotalItems] = useState(0);
    const [isLoading, setIsLoading] = useState(true);
    const [isSaving, setIsSaving] = useState(false);
    const [stats, setStats] = useState({ active: 0, expiring: 0, expired: 0, totalAgents: 0 });
    const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' } | null>(null);

    const showToast = (message: string, type: 'success' | 'error' = 'success') => {
        setToast({ message, type });
        setTimeout(() => setToast(null), 3500);
    };

    const [search, setSearch] = useState('');
    const [searchInput, setSearchInput] = useState(''); // for debouncing
    const [statusFilter, setStatusFilter] = useState('All');
    const [vendorFilter, setVendorFilter] = useState('All');
    const [currentPage, setCurrentPage] = useState(1);
    const [itemsPerPage, setItemsPerPage] = useState(10);
    
    // Dynamic Filter Options
    const [availableVendors, setAvailableVendors] = useState<string[]>(['All']);
    const [allSources, setAllSources] = useState<{ source: string, source_type: string, count?: number }[]>([]);
    const [availableSourceTypes, setAvailableSourceTypes] = useState<string[]>(['All']);
    const [availableAssetTypes, setAvailableAssetTypes] = useState<string[]>(['All']);
    const [sourceFilter, setSourceFilter] = useState('All');
    const [sourceTypeFilter, setSourceTypeFilter] = useState('All');
    const [assetTypeFilter, setAssetTypeFilter] = useState('All');

    const [editDef, setEditDef] = useState<EOSLDefinition | null>(null);
    const [showAddModal, setShowAddModal] = useState(false);
    const [deleteId, setDeleteId] = useState<string | number | null>(null);

    // Debounce search input
    useEffect(() => {
        const timer = setTimeout(() => {
            setSearch(searchInput);
            setCurrentPage(1);
        }, 300);
        return () => clearTimeout(timer);
    }, [searchInput]);

    // Fetch Stats and Options
    useEffect(() => {
        const fetchStats = async () => {
            try {
                const res = await fetch('/api/stats');
                if (res.ok) {
                    const data = await res.json();
                    setStats(data);
                }
            } catch (err) {
                console.error("Failed to fetch stats", err);
            }
        };

        const fetchOptions = async () => {
            try {
                const res = await fetch('/api/options');
                if (res.ok) {
                    const data = await res.json();
                    if (data.vendors) setAvailableVendors(data.vendors);
                    if (data.sources) setAllSources(data.sources);
                    if (data.sourceTypes) setAvailableSourceTypes(data.sourceTypes);
                    if (data.assetTypes) setAvailableAssetTypes(data.assetTypes);
                }
            } catch (err) {
                console.error("Failed to fetch filter options", err);
            }
        };

        fetchStats();
        fetchOptions();
    }, []);

    // Filtered Sources list for the 'All Sources' dropdown (showing dynamic record counts)
    const visibleSourcesList = useMemo(() => {
        let filtered = allSources;
        if (sourceTypeFilter !== 'All') {
            filtered = allSources.filter(s => s.source_type === sourceTypeFilter);
        }
        
        // Aggregate counts by source
        const map = new Map<string, number>();
        for (const s of filtered) {
           map.set(s.source, (map.get(s.source) || 0) + (s.count || 0));
        }

        const list = Array.from(map.entries())
            .sort((a, b) => a[0].localeCompare(b[0]))
            .map(([source, count]) => ({
                source,
                label: count > 0 ? `${source} (${count.toLocaleString()})` : source
            }));

        return [{ source: 'All', label: 'All Sources' }, ...list];
    }, [allSources, sourceTypeFilter]);

    // Fetch Data
    const fetchData = useCallback(async () => {
        setIsLoading(true);
        try {
            const query = new URLSearchParams({
                page: String(currentPage),
                limit: String(itemsPerPage),
                search: search,
                status: statusFilter,
                vendor: vendorFilter,
                assetType: assetTypeFilter,
                source: sourceFilter,
                sourceType: sourceTypeFilter
            });
            const res = await fetch(`/api/os?${query.toString()}`);
            if (res.ok) {
                const json = await res.json();
                setDefinitions(json.data);
                setTotalItems(json.total);
            }
        } catch (err) {
            console.error("Failed to fetch data", err);
        } finally {
            setIsLoading(false);
        }
    }, [currentPage, itemsPerPage, search, statusFilter, vendorFilter, assetTypeFilter, sourceFilter, sourceTypeFilter]);

    useEffect(() => {
        fetchData();
    }, [fetchData]);

    const handleSave = async (def: EOSLDefinition) => {
        setIsSaving(true);
        const isEdit = !!def.id && def.id !== '';
        const payload = {
            vendor: def.vendor,
            product_id: def.product_id ?? '',
            asset_type: def.assetType,
            description: def.osName,
            end_of_support: def.eos,
            end_of_life: def.eol,
            status: def.status,
            source: def.source ?? 'Manual Entry',
            source_type: def.sourceType ?? 'First Party',
        };

        try {
            let res: Response;
            if (isEdit) {
                res = await fetch(`/api/eosl/${def.id}`, {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                });
            } else {
                res = await fetch('/api/eosl', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload),
                });
            }

            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.message ?? 'Unknown error');
            }

            showToast(isEdit ? 'Record updated successfully.' : 'Record created successfully.', 'success');
            setShowAddModal(false);
            setEditDef(null);
            fetchData(); // Refresh the table
        } catch (err: any) {
            showToast(`Save failed: ${err.message}`, 'error');
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async (id: string | number) => {
        try {
            const res = await fetch(`/api/eosl/${id}`, { method: 'DELETE' });
            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.message ?? 'Unknown error');
            }
            showToast('Record deleted successfully.', 'success');
            setDeleteId(null);
            fetchData(); // Refresh the table
        } catch (err: any) {
            showToast(`Delete failed: ${err.message}`, 'error');
            setDeleteId(null);
        }
    };

    return (
        <div className={styles.wrapper}>
            {/* Toast Notification */}
            {toast && (
                <div className={`${styles.toast} ${toast.type === 'error' ? styles.toastError : styles.toastSuccess}`}>
                    {toast.type === 'success' ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />}
                    <span>{toast.message}</span>
                </div>
            )}
            {/* Stat Cards */}
            <div className={styles.statsGrid}>
                <div className={styles.statCard}>
                    <div className={`${styles.statIcon} ${styles.iconblue}`}>
                        <ShieldCheck size={22} />
                    </div>
                    <div>
                        <div className={styles.statLabel}>Supported Assets</div>
                        <div className={styles.statValue}>{stats.active.toLocaleString()}</div>
                        <div className={styles.statSub}>Definitions in active support</div>
                    </div>
                </div>
                <div className={styles.statCard}>
                    <div className={`${styles.statIcon} ${styles.iconamber}`}>
                        <Clock size={22} />
                    </div>
                    <div>
                        <div className={styles.statLabel}>Expiring Soon</div>
                        <div className={`${styles.statValue} ${styles.amber}`}>{stats.expiring.toLocaleString()}</div>
                        <div className={styles.statSub}>EOS within 12 months</div>
                    </div>
                </div>
                <div className={styles.statCard}>
                    <div className={`${styles.statIcon} ${styles.iconred}`}>
                        <AlertTriangle size={22} />
                    </div>
                    <div>
                        <div className={styles.statLabel}>End of Life</div>
                        <div className={`${styles.statValue} ${styles.red}`}>{stats.expired.toLocaleString()}</div>
                        <div className={styles.statSub}>Critical — migrate immediately</div>
                    </div>
                </div>
                <div className={styles.statCard}>
                    <div className={`${styles.statIcon} ${styles.iconpurple}`}>
                        <Server size={22} />
                    </div>
                    <div>
                        <div className={styles.statLabel}>Total Assets Covered</div>
                        <div className={styles.statValue}>{stats.totalAgents.toLocaleString()}</div>
                        <div className={styles.statSub}>Across all EOSL definitions</div>
                    </div>
                </div>
            </div>

            {/* Table Card */}
            <div className={styles.tableCard}>
                {/* Toolbar */}
                <div className={styles.toolbar}>
                    <div className={styles.toolbarLeft}>
                        <div className={styles.searchBox}>
                            <Search size={16} className={styles.searchIcon} />
                            <input
                                className={styles.searchInput}
                                placeholder="Search OS, version, vendor..."
                                value={searchInput}
                                onChange={e => { setSearchInput(e.target.value); }}
                            />
                        </div>
                        <select
                            className={styles.filterSelect}
                            value={statusFilter}
                            onChange={e => { setStatusFilter(e.target.value); setCurrentPage(1); }}
                        >
                            <option value="All">All Status</option>
                            <option value="active">Active</option>
                            <option value="expiring">Expiring</option>
                            <option value="expired">Expired</option>
                        </select>
                        <select
                            className={styles.filterSelect}
                            value={vendorFilter}
                            onChange={e => { setVendorFilter(e.target.value); setCurrentPage(1); }}
                        >
                            {availableVendors.map(v => <option key={v} value={v}>{v === 'All' ? 'All Vendors' : v}</option>)}
                        </select>
                        <select
                            className={styles.filterSelect}
                            value={sourceTypeFilter}
                            onChange={e => {
                                setSourceTypeFilter(e.target.value);
                                setSourceFilter('All'); // Reset source filter when type changes
                                setCurrentPage(1);
                            }}
                        >
                            {availableSourceTypes.map(st => <option key={st} value={st}>{st === 'All' ? 'All Source Types' : st}</option>)}
                        </select>
                        <select
                            className={styles.filterSelect}
                            value={sourceFilter}
                            onChange={e => { setSourceFilter(e.target.value); setCurrentPage(1); }}
                        >
                            {visibleSourcesList.map(s => <option key={s.source} value={s.source}>{s.label}</option>)}
                        </select>
                        <select
                            className={styles.filterSelect}
                            value={assetTypeFilter}
                            onChange={e => { setAssetTypeFilter(e.target.value); setCurrentPage(1); }}
                        >
                            {availableAssetTypes.map(at => <option key={at} value={at}>{at === 'All' ? 'All Asset Types' : at}</option>)}
                        </select>
                    </div>
                    <button className={styles.addBtn} onClick={() => setShowAddModal(true)}>
                        <Plus size={16} /> Add EOSL Definition
                    </button>
                </div>

                {/* Table */}
                <div className={styles.tableWrapper}>
                    <table className={styles.table}>
                        <thead>
                            <tr>
                                <th><input type="checkbox" /></th>
                                <th>Product / System</th>
                                <th>Asset Type</th>
                                <th>Vendor</th>
                                <th>Version / Build</th>
                                <th>End of Support</th>
                                <th>End of Life</th>
                                <th>Agents Affected</th>
                                <th>Status</th>
                                <th>Source</th>
                                <th>Source Type</th>
                                <th>Notes</th>
                                <th>Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {isLoading ? (
                                <tr>
                                    <td colSpan={11} style={{ textAlign: 'center', padding: '3rem' }}>
                                        <Loader2 size={32} className="animate-spin" style={{ margin: '0 auto', color: 'var(--primary)', animation: 'spin 1s linear infinite' }} />
                                    </td>
                                </tr>
                            ) : definitions.length === 0 ? (
                                <tr>
                                    <td colSpan={11} className={styles.emptyRow}>
                                        No OS definitions match your filters.
                                    </td>
                                </tr>
                            ) : (
                                definitions.map((def) => (
                                    <tr key={def.id} className={def.status === 'expired' ? styles.expiredRow : ''}>
                                        <td><input type="checkbox" /></td>
                                         <td>
                                            <div className={styles.osCell}>
                                                {def.is_manual_override ? (
                                                    <span title="Manual Override Active (Locked from Sync)">
                                                        <Lock size={12} style={{ color: '#d97706', marginRight: 4 }} />
                                                    </span>
                                                ) : null}
                                                <span className={styles.osName} title={def.osName}>{def.osName?.length > 40 ? def.osName.substring(0, 40) + '...' : def.osName}</span>
                                            </div>
                                        </td>
                                        <td>
                                            <span className={styles.assetTypeBadge}>{def.assetType}</span>
                                        </td>
                                        <td>
                                            <div className={styles.vendorCell}>
                                                <span className={styles.vendorIcon}>{VENDOR_ICONS[def.vendor] ?? '💻'}</span>
                                                {def.vendor}
                                            </div>
                                        </td>
                                        <td className={styles.mono} title={def.version}>{def.version?.length > 20 ? def.version.substring(0, 20) + '...' : (def.version || '-')}</td>
                                        <td className={`${styles.dateCell} ${def.status !== 'active' ? styles.warnDate : ''}`}>
                                            {def.eos || '-'}
                                        </td>
                                        <td className={`${styles.dateCell} ${def.status === 'expired' ? styles.dangerDate : def.status === 'expiring' ? styles.warnDate : ''}`}>
                                            {def.eol || '-'}
                                        </td>
                                        <td>
                                            <span className={styles.agentBadge}>{def.agentsAffected || 0}</span>
                                        </td>
                                        <td><StatusBadge status={def.status} /></td>                                            <td className={styles.notesCell} title={def.source}>{def.source || '—'}</td>
                                        <td>
                                            <span className={`${styles.sourceTypeBadge} ${def.sourceType === 'First Party' ? styles.firstParty : styles.thirdParty}`}>
                                                {def.sourceType || '—'}
                                            </span>
                                        </td>
                                        <td className={styles.notesCell} title={def.notes}>{def.notes ? (def.notes.length > 20 ? def.notes.substring(0, 20) + '...' : def.notes) : '—'}</td>
                                        <td>
                                            <div className={styles.actions}>
                                                <button className={styles.editBtn} title="Edit" onClick={() => setEditDef(def)}>
                                                    <Edit2 size={15} />
                                                </button>
                                                <button className={styles.deleteBtn} title="Delete" onClick={() => setDeleteId(def.id)}>
                                                    <Trash2 size={15} />
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                ))
                            )}
                        </tbody>
                    </table>
                </div>

                {/* Pagination */}
                <div className={styles.paginationWrapper}>
                    <Pagination
                        currentPage={currentPage}
                        totalItems={totalItems}
                        itemsPerPage={itemsPerPage}
                        onPageChange={setCurrentPage}
                        onItemsPerPageChange={(size) => { setItemsPerPage(size); setCurrentPage(1); }}
                    />
                </div>
            </div>

            {/* Add/Edit Modal and Delete Confirm code remains the same */}
            {showAddModal && (
                <AddEditModal availableVendors={availableVendors} onClose={() => setShowAddModal(false)} onSave={handleSave} isSaving={isSaving} />
            )}

            {editDef && (
                <AddEditModal availableVendors={availableVendors} definition={editDef} onClose={() => setEditDef(null)} onSave={handleSave} isSaving={isSaving} />
            )}

            {deleteId && (
                <div className={styles.modalOverlay} onClick={() => setDeleteId(null)}>
                    <div className={styles.confirmModal} onClick={(e) => e.stopPropagation()}>
                        <div className={styles.confirmIcon}><AlertTriangle size={32} /></div>
                        <h3 className={styles.confirmTitle}>Delete EOSL Definition?</h3>
                        <p className={styles.confirmText}>
                            This will permanently remove the definition. This action cannot be undone.
                        </p>
                        <div className={styles.confirmActions}>
                            <button className={styles.cancelBtn} onClick={() => setDeleteId(null)}>Cancel</button>
                            <button className={styles.dangerBtn} onClick={() => handleDelete(deleteId)}>Delete</button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}
