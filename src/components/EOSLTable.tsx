import styles from './AgentTable.module.css';
import { Eye, Trash2, ChevronDown, Filter, Plus } from 'lucide-react';
import { ASSET_DATABASE } from '@/lib/osData';

const EOSLTable = () => {
    const assetData = Object.values(ASSET_DATABASE);

    return (
        <div className={styles.tableWrapper}>
            <div className={styles.tableControls}>
                <div className={styles.searchContainer}>
                    <input type="text" placeholder="Search OS or Version..." className={styles.searchInput} />
                </div>
                <div className={styles.rightControls}>
                    <button className={styles.filterBtn}>All <ChevronDown size={14} /></button>
                    <button className={styles.iconBtn}><Filter size={18} /></button>
                    <button className={styles.actionBtn}><Plus size={16} /> Add EOSL Definition</button>
                </div>
            </div>

            <table className={styles.table}>
                <thead>
                    <tr>
                        <th className={styles.checkboxCell}><input type="checkbox" /></th>
                        <th>Asset Name</th>
                        <th>Version/Build</th>
                        <th>End of Support</th>
                        <th>End of Life</th>
                        <th>Status</th>
                        <th>Last Updated</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {assetData.map((asset, index) => (
                        <tr key={index}>
                            <td className={styles.checkboxCell}><input type="checkbox" /></td>
                            <td>
                                <div className={styles.idCell}>
                                    <span className={`${styles.statusDot} ${asset.status === 'active' ? styles.online : asset.status === 'expiring' ? styles.warning : styles.offline}`}></span>
                                    <span style={{ color: 'var(--primary)', fontWeight: 600 }}>{asset.name}</span>
                                </div>
                            </td>
                            <td>{asset.version}</td>
                            <td>{asset.eos}</td>
                            <td>{asset.eol}</td>
                            <td>
                                <span style={{
                                    textTransform: 'uppercase',
                                    fontSize: '11px',
                                    fontWeight: 700,
                                    color: asset.status === 'active' ? '#16a34a' : asset.status === 'expiring' ? '#d97706' : '#dc2626'
                                }}>
                                    {asset.status}
                                </span>
                            </td>
                            <td>Jan 05, 2026</td>
                            <td>
                                <div className={styles.actions}>
                                    <button className={styles.viewBtn}>Edit</button>
                                    <button className={styles.deleteBtn}><Trash2 size={16} /></button>
                                </div>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

export default EOSLTable;
