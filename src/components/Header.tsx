"use client";

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import styles from './Header.module.css';
import {
    Bell,
    HelpCircle,
    MessageSquare,
    Plus,
    Search,
    Settings2,
    Upload,
    User,
    ShieldAlert,
    LogOut
} from 'lucide-react';

const Header = () => {
    const pathname = usePathname();
    const [isDropdownOpen, setIsDropdownOpen] = useState(false);

    const isEOSLPage = pathname === '/eosl-management';

    return (
        <header className={styles.header}>
            <div className={styles.logoText}>
                <span className={styles.motadata}>motadata</span>
            </div>

            <div className={styles.breadcrumbs}>
                <span>Admin</span>
                <span className={styles.separator}>›</span>
                {isEOSLPage ? (
                    <>
                        <span>Global Config</span>
                        <span className={styles.separator}>›</span>
                        <span className={styles.current}>EOSL Management</span>
                    </>
                ) : (
                    <>
                        <span>Discovery And Agents</span>
                        <span className={styles.separator}>›</span>
                        <span className={styles.current}>Agents</span>
                    </>
                )}
            </div>

            <div className={styles.actions}>
                <button className={styles.actionBtn}><Plus size={18} /></button>
                <button className={styles.actionBtn}><Upload size={18} /></button>
                <button className={styles.actionBtn}><Search size={18} /></button>
                <button className={styles.actionBtn}><Bell size={18} /></button>
                <button className={styles.actionBtn}><MessageSquare size={18} /></button>
                <button className={styles.actionBtn}><HelpCircle size={18} /></button>
                <button className={styles.actionBtn}><Settings2 size={18} /></button>
                <div className={styles.profile}>
                    <div
                        className={styles.avatar}
                        onClick={() => setIsDropdownOpen(!isDropdownOpen)}
                    >
                        SA
                    </div>

                    {isDropdownOpen && (
                        <div className={styles.dropdown}>
                            <div className={styles.dropdownItem}>
                                <User size={16} />
                                <span>My Profile</span>
                            </div>
                            <Link href="/eosl-management" className={styles.dropdownItem}>
                                <ShieldAlert size={16} />
                                <span>Manage EOSL</span>
                            </Link>
                            <div className={styles.dropdownDivider}></div>
                            <div className={styles.dropdownItem}>
                                <LogOut size={16} />
                                <span>Logout</span>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </header>
    );
};

export default Header;
