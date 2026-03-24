'use client';

import styles from './Pagination.module.css';
import { ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight } from 'lucide-react';

interface PaginationProps {
    currentPage: number;
    totalItems: number;
    itemsPerPage: number;
    onPageChange: (page: number) => void;
    onItemsPerPageChange: (size: number) => void;
}

const Pagination = ({
    currentPage,
    totalItems,
    itemsPerPage,
    onPageChange,
    onItemsPerPageChange
}: PaginationProps) => {
    const totalPages = Math.ceil(totalItems / itemsPerPage);
    const startItem = (currentPage - 1) * itemsPerPage + 1;
    const endItem = Math.min(currentPage * itemsPerPage, totalItems);

    const renderPageButtons = () => {
        const buttons = [];
        const maxVisible = 5;

        let startPage = Math.max(1, currentPage - 2);
        let endPage = Math.min(totalPages, startPage + maxVisible - 1);

        if (endPage - startPage < maxVisible - 1) {
            startPage = Math.max(1, endPage - maxVisible + 1);
        }

        for (let i = startPage; i <= endPage; i++) {
            buttons.push(
                <button
                    key={i}
                    className={`${styles.pageBtn} ${currentPage === i ? styles.active : ''}`}
                    onClick={() => onPageChange(i)}
                >
                    {i}
                </button>
            );
        }

        if (endPage < totalPages) {
            if (endPage < totalPages - 1) buttons.push(<span key="ell" className={styles.ellipsis}>...</span>);
            buttons.push(
                <button key={totalPages} className={styles.pageBtn} onClick={() => onPageChange(totalPages)}>
                    {totalPages}
                </button>
            );
        }

        return buttons;
    };

    return (
        <div className={styles.pagination}>
            <div className={styles.left}>
                <button
                    className={styles.navBtn}
                    disabled={currentPage === 1}
                    onClick={() => onPageChange(1)}
                >
                    <ChevronsLeft size={16} />
                </button>
                <button
                    className={styles.navBtn}
                    disabled={currentPage === 1}
                    onClick={() => onPageChange(currentPage - 1)}
                >
                    <ChevronLeft size={16} />
                </button>

                <div className={styles.pages}>
                    {renderPageButtons()}
                </div>

                <button
                    className={styles.navBtn}
                    disabled={currentPage === totalPages}
                    onClick={() => onPageChange(currentPage + 1)}
                >
                    <ChevronRight size={16} />
                </button>
                <button
                    className={styles.navBtn}
                    disabled={currentPage === totalPages}
                    onClick={() => onPageChange(totalPages)}
                >
                    <ChevronsRight size={16} />
                </button>

                <div className={styles.pageSize}>
                    <select
                        className={styles.select}
                        value={itemsPerPage}
                        onChange={(e) => onItemsPerPageChange(Number(e.target.value))}
                    >
                        <option value={10}>10</option>
                        <option value={15}>15</option>
                        <option value={20}>20</option>
                        <option value={50}>50</option>
                    </select>
                    <span className={styles.mutedText}>Items Per Page</span>
                </div>
            </div>

            <div className={styles.right}>
                <span className={styles.mutedText}>
                    Showing {startItem}-{endItem} of {totalItems} Items
                </span>
            </div>
        </div>
    );
};

export default Pagination;
