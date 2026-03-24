import styles from './StatCards.module.css';
import { ShieldCheck, Clock, AlertTriangle } from 'lucide-react';

const EOSLStatCards = () => {
    return (
        <div className={styles.statContainer}>
            <div className={styles.card}>
                <div className={styles.cardLabel}>Supported OS</div>
                <div className={styles.cardValue} style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    < ShieldCheck size={24} color="#0ea5e9" />
                    42
                </div>
                <div className={styles.cardSubtext}>
                    <span className={styles.positive}>+3</span> added this month
                </div>
            </div>

            <div className={styles.card}>
                <div className={styles.cardLabel}>Expiring (1 yr)</div>
                <div className={styles.cardValue} style={{ display: 'flex', alignItems: 'center', gap: '10px', color: '#d97706' }}>
                    <Clock size={24} />
                    12
                </div>
                <div className={styles.progressBar}>
                    <div className={styles.progressInner} style={{ width: '28%', backgroundColor: '#d97706' }}></div>
                </div>
                <div className={styles.progressLabels}>
                    <span>Requires Action</span>
                </div>
            </div>

            <div className={styles.card}>
                <div className={styles.cardLabel}>End of Life</div>
                <div className={styles.cardValue} style={{ display: 'flex', alignItems: 'center', gap: '10px', color: '#dc2626' }}>
                    <AlertTriangle size={24} />
                    8
                </div>
                <div className={styles.progressLabels}>
                    <span>Critical Migration Needed</span>
                </div>
            </div>
        </div>
    );
};

export default EOSLStatCards;
