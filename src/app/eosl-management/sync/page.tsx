import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';
import EOSLSubMenu from '@/components/EOSLSubMenu';
import SyncSettingsPage from '@/components/SyncSettingsPage';
import { MessageCircle } from 'lucide-react';
import styles from '../../page.module.css';

export default function SyncSettings() {
    return (
        <div className={styles.container}>
            <Sidebar />
            <Header />

            <div className={styles.mainLayout}>
                <EOSLSubMenu />

                <main className={styles.content}>
                    <div className={styles.contentHeader}>
                        <div className={styles.titleArea}>
                            <h1 className={styles.title}>Sync Settings</h1>
                            <p style={{ margin: '4px 0 0', fontSize: 13, color: 'var(--text-muted)' }}>
                                Trigger on-demand data pulls from vendor sources into the master database.
                            </p>
                        </div>
                    </div>

                    <div className={styles.scrollContent}>
                        <SyncSettingsPage />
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
