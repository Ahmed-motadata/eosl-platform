import styles from './Sidebar.module.css';
import {
    BarChart3,
    Box,
    Cpu,
    Database,
    LayoutDashboard,
    Network,
    Settings,
    ShieldCheck,
    Users
} from 'lucide-react';

const Sidebar = () => {
    const navItems = [
        { icon: <LayoutDashboard size={20} />, active: false },
        { icon: <Users size={20} />, active: false },
        { icon: <Box size={20} />, active: false },
        { icon: <Database size={20} />, active: false },
        { icon: <Network size={20} />, active: true },
        { icon: <Cpu size={20} />, active: false },
        { icon: <BarChart3 size={20} />, active: false },
        { icon: <ShieldCheck size={20} />, active: false },
        { icon: <Settings size={20} />, active: false },
    ];

    return (
        <aside className={styles.sidebar}>
            <div className={styles.logo}>
                <div className={styles.logoDots}>
                    <span></span><span></span><span></span>
                </div>
            </div>
            <nav className={styles.nav}>
                {navItems.map((item, index) => (
                    <div key={index} className={`${styles.navItem} ${item.active ? styles.active : ''}`}>
                        {item.icon}
                    </div>
                ))}
            </nav>
        </aside>
    );
};

export default Sidebar;
