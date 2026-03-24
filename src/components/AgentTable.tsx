'use client';

import { useState, useMemo } from 'react';
import styles from './AgentTable.module.css';
import { Eye, Trash2, ChevronDown, Filter } from 'lucide-react';
import { ASSET_DATABASE, generateAgents } from '@/lib/osData';
import Pagination from './Pagination';

const AgentTable = () => {
    const [currentPage, setCurrentPage] = useState(1);
    const [itemsPerPage, setItemsPerPage] = useState(10);

    // Generate 159 agents once
    const allAgents = useMemo(() => generateAgents(159), []);

    const totalItems = allAgents.length;
    const paginatedAgents = useMemo(() => {
        const start = (currentPage - 1) * itemsPerPage;
        return allAgents.slice(start, start + itemsPerPage);
    }, [currentPage, itemsPerPage, allAgents]);

    const handlePageChange = (page: number) => {
        setCurrentPage(page);
    };

    const handleItemsPerPageChange = (size: number) => {
        setItemsPerPage(size);
        setCurrentPage(1); // Reset to first page when size changes
    };

    return (
        <div className={styles.tableWrapper}>
            <div className={styles.tableControls}>
                <div className={styles.searchContainer}>
                    <input type="text" placeholder="Select field to search..." className={styles.searchInput} />
                </div>
                <div className={styles.rightControls}>
                    <button className={styles.filterBtn}>All <ChevronDown size={14} /></button>
                    <button className={styles.iconBtn}><Filter size={18} /></button>
                    <button className={styles.actionBtn}>Agent Actions</button>
                </div>
            </div>

            <table className={styles.table}>
                <thead>
                    <tr>
                        <th className={styles.checkboxCell}><input type="checkbox" /></th>
                        <th>ID</th>
                        <th>Host Name</th>
                        <th>IP Address</th>
                        <th>Poller</th>
                        <th>OS</th>
                        <th>Version</th>
                        <th>End of Support</th>
                        <th>End of Life</th>
                        <th>Last Sync Date</th>
                        <th>Credential Profile</th>
                        <th>Architecture</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {paginatedAgents.map((agent, index) => {
                        const osInfo = ASSET_DATABASE[agent.os_id];
                        return (
                            <tr key={index}>
                                <td className={styles.checkboxCell}><input type="checkbox" /></td>
                                <td>
                                    <div className={styles.idCell}>
                                        <span className={`${styles.statusDot} ${styles[agent.status] || styles.offline}`}></span>
                                        {agent.id}
                                    </div>
                                </td>
                                <td>{agent.host}</td>
                                <td>{agent.ip}</td>
                                <td>{agent.poller}</td>
                                <td>{osInfo?.name}</td>
                                <td>{osInfo?.version}</td>
                                <td className={styles.dateCell} style={{
                                    color: osInfo?.status === 'expired' ? '#dc2626' : osInfo?.status === 'expiring' ? '#d97706' : 'inherit',
                                    fontWeight: osInfo?.status !== 'active' ? 500 : 400
                                }}>
                                    {osInfo?.eos}
                                </td>
                                <td className={styles.dateCell} style={{
                                    color: osInfo?.status === 'expired' ? '#dc2626' : osInfo?.status === 'expiring' ? '#d97706' : 'inherit',
                                    fontWeight: osInfo?.status !== 'active' ? 500 : 400
                                }}>
                                    {osInfo?.eol}
                                </td>
                                <td>{agent.date}</td>
                                <td>{agent.status === 'online' ? 'Default' : 'Adarsh Fulmo'}</td>
                                <td>64 BIT</td>
                                <td>
                                    <div className={styles.actions}>
                                        <button className={styles.viewBtn}><Eye size={16} /></button>
                                        <button className={styles.deleteBtn}><Trash2 size={16} /></button>
                                    </div>
                                </td>
                            </tr>
                        );
                    })}
                </tbody>
            </table>

            <div style={{ padding: '0 20px 20px' }}>
                <Pagination
                    currentPage={currentPage}
                    totalItems={totalItems}
                    itemsPerPage={itemsPerPage}
                    onPageChange={handlePageChange}
                    onItemsPerPageChange={handleItemsPerPageChange}
                />
            </div>
        </div>
    );
};

export default AgentTable;
