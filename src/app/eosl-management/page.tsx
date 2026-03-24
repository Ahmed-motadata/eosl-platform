import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';
import EOSLSubMenu from '@/components/EOSLSubMenu';
import EOSLManagementPage from '@/components/EOSLManagementPage';
import { MessageCircle } from 'lucide-react';
import styles from '../page.module.css';

export default function EOSLManagement() {
    return (
        <div className={styles.container}>
            <Sidebar />
            <Header />

            <div className={styles.mainLayout}>
                <EOSLSubMenu />

                <main className={styles.content}>
                    <div className={styles.contentHeader}>
                        <div className={styles.titleArea}>
                            <h1 className={styles.title}>EOSL Management Platform</h1>
                            <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
                                Manage EOSL definitions for Software, Hardware, Network Devices, and more.
                            </p>
                        </div>
                        <div className={styles.topActions}>
                            <button className={styles.refreshBtn} title="Refresh">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M21.5 2v6h-6M2.5 22v-6h6M2 12c0-4.4 3.6-8 8-8 3.3 0 6.2 2 7.4 4.9M22 12c0 4.4-3.6 8-8 8-3.3 0-6.2-2-7.4-4.9" />
                                </svg>
                            </button>
                        </div>
                    </div>

                    <div className={styles.scrollContent}>
                        <EOSLManagementPage />
                    </div>
                </main>
            </div>

            <button className={styles.chatButton}>
                <MessageCircle size={20} />
                <span>Chat</span>
            </button>
        </div>
    );
}
