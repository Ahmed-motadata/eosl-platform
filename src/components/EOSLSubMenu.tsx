'use client';

import styles from './SubMenu.module.css';
import Link from 'next/link';
import { usePathname } from 'next/navigation';

const EOSLSubMenu = () => {
    const pathname = usePathname();

    const menuItems = [
        { label: 'EOSL Definitions', href: '/eosl-management' },
        { label: 'Sync Settings', href: '/eosl-management/sync' },
    ];

    return (
        <div className={styles.submenu}>
            <h2 className={styles.title}>EOSL Platform</h2>
            <ul className={styles.menuList}>
                {menuItems.map((item) => (
                    <li
                        key={item.href}
                        className={`${styles.menuItem} ${pathname === item.href ? styles.active : ''}`}
                    >
                        <Link href={item.href} style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}>
                            {item.label}
                        </Link>
                    </li>
                ))}
            </ul>
        </div>
    );
};

export default EOSLSubMenu;
