import React from "react";

export interface PaginationControlsProps {
  page: number;
  totalPages: number;
  total: number;
  pageSize?: number;
  onPageChange: (nextPage: number) => void;
  onPageSizeChange?: (nextSize: number) => void;
  disabled?: boolean;
}

export const PaginationControls: React.FC<PaginationControlsProps> = ({
  page,
  totalPages,
  total,
  pageSize,
  onPageChange,
  onPageSizeChange,
  disabled = false,
}) => {
  const effectiveTotalPages = Math.max(1, totalPages);

  return (
    <nav className="pagination-bar" aria-label="Pagination">
      <div className="pagination-info">
        Page <strong>{page}</strong> of <strong>{effectiveTotalPages}</strong> ({total} total)
      </div>
      <div className="pagination-actions">
        {onPageSizeChange && pageSize !== undefined && (
          <label className="pagination-size-label">
            <span>Per page</span>
            <select
              value={pageSize}
              disabled={disabled}
              onChange={(e) => onPageSizeChange(Number(e.currentTarget.value))}
            >
              <option value={5}>5</option>
              <option value={10}>10</option>
              <option value={20}>20</option>
            </select>
          </label>
        )}
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={disabled || page <= 1}
          onClick={() => onPageChange(page - 1)}
        >
          Previous
        </button>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={disabled || page >= totalPages}
          onClick={() => onPageChange(page + 1)}
        >
          Next
        </button>
      </div>
    </nav>
  );
};
