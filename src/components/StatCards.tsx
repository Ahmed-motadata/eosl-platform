import styles from './StatCards.module.css';

const StatCards = () => {
    return (
        <div className={styles.statContainer}>
            <div className={styles.card}>
                <div className={styles.cardLabel}>Total Machines</div>
                <div className={styles.cardValue}>159</div>
                <div className={styles.cardSubtext}>
                    <span className={styles.positive}>+0</span> in the last 24 hours
                </div>
            </div>

            <div className={styles.card}>
                <div className={styles.cardLabel}>Agent Availability</div>
                <div className={styles.progressHeader}>
                    <span className={styles.progressValue}>0.63%</span>
                </div>
                <div className={styles.progressBar}>
                    <div className={styles.progressInner} style={{ width: '0.63%' }}></div>
                </div>
                <div className={styles.progressLabels}>
                    <span className={styles.online}>Online: 1</span>
                    <span className={styles.offline}>Offline: 158</span>
                </div>
            </div>

            <div className={styles.card}>
                <div className={styles.cardLabel}>Active Upgrades</div>
                <div className={styles.cardValue}>0</div>
                <div className={styles.progressLabels}>
                    <span>In Progress: 0</span>
                    <span>Queued: 0</span>
                </div>
            </div>
        </div>
    );
};

export default StatCards;
