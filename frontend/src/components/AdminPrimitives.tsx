import type { ReactNode } from "react";
import { X } from "lucide-react";

export type TableColumn<T> = {
  key: string;
  heading: string;
  render: (row: T) => ReactNode;
};

export function DataTable<T extends { id: string }>({
  rows,
  columns,
  emptyTitle = "Nothing to show",
  emptyMessage = "There are no records to display yet.",
}: {
  rows: T[];
  columns: TableColumn<T>[];
  emptyTitle?: string;
  emptyMessage?: string;
}) {
  if (rows.length === 0) {
    return <FeedbackState title={emptyTitle} message={emptyMessage} />;
  }
  return (
    <div className="table-scroll">
      <table className="admin-table">
        <thead><tr>{columns.map((column) => <th scope="col" key={column.key}>{column.heading}</th>)}</tr></thead>
        <tbody>{rows.map((row) => <tr key={row.id}>{columns.map((column) => <td key={column.key}>{column.render(row)}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}

export function StatusBadge({ label, status = "neutral" }: { label: string; status?: "success" | "warning" | "danger" | "neutral" }) {
  return <span className={"status-badge status-" + status}><i aria-hidden="true" />{label}</span>;
}

export function DetailDrawer({ title, description, open, onClose, children }: {
  title: string;
  description?: string;
  open: boolean;
  onClose: () => void;
  children: ReactNode;
}) {
  if (!open) return null;
  return <div className="drawer-layer">
    <button className="drawer-backdrop" aria-label="Close details" onClick={onClose} />
    <section className="detail-drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title">
      <header><div><h2 id="drawer-title">{title}</h2>{description && <p>{description}</p>}</div><button className="drawer-close" onClick={onClose} aria-label="Close details"><X size={18}/></button></header>
      <div className="drawer-content">{children}</div>
    </section>
  </div>;
}

export function ConfirmDialog({ title, message, confirmLabel = "Confirm", open, busy = false, onCancel, onConfirm }: {
  title: string;
  message: string;
  confirmLabel?: string;
  open: boolean;
  busy?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}) {
  if (!open) return null;
  return <div className="dialog-layer">
    <button className="dialog-backdrop" aria-label="Cancel action" onClick={onCancel} />
    <section className="confirm-dialog" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-message">
      <h2 id="confirm-title">{title}</h2><p id="confirm-message">{message}</p>
      <div className="dialog-actions"><button className="secondary-button" onClick={onCancel} disabled={busy}>Cancel</button><button className="primary-button" onClick={onConfirm} disabled={busy}>{busy ? "Working…" : confirmLabel}</button></div>
    </section>
  </div>;
}

export function FeedbackState({ title, message, kind = "empty", action }: {
  title: string;
  message: string;
  kind?: "empty" | "error" | "success" | "loading";
  action?: ReactNode;
}) {
  return <div className={"feedback feedback-" + kind} role={kind === "error" ? "alert" : "status"}>
    {kind === "loading" && <span className="loading-spinner" aria-hidden="true" />}
    <strong>{title}</strong><span>{message}</span>{action}
  </div>;
}
