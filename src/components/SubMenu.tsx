import styles from './SubMenu.module.css';

const SubMenu = () => {
    const menuItems = [
        "Agent Installation",
        "Agent Build",
        "Agent Installation History",
        "Agent",
        "Mobile Agents",
        "Discovery Poller",
        "Agent Credential Profile",
        "Agent Audit"
    ];

    return (
        <div className={styles.submenu}>
            <h2 className={styles.title}>Agents</h2>
            <ul className={styles.menuList}>
                {menuItems.map((item, index) => (
                    <li
                        key={index}
                        className={`${styles.menuItem} ${item === 'Agent' ? styles.active : ''}`}
                    >
                        {item}
                    </li>
                ))}
            </ul>
        </div>
    );
};

export default SubMenu;
