import React from "react";
import { useAlerts } from "../context/AlertContext";

/**
 * Renders active toast alerts. Error alerts use role="alert"; success/info
 * notifications use role="status" so upload-rule alert assertions stay exact.
 */
export const AlertBanner: React.FC = () => {
  const { alerts, dismissAlert } = useAlerts();

  if (alerts.length === 0) return null;

  return (
    <div className="toast-stack" aria-label="Notifications">
      {alerts.map((item) => {
        const isError = item.kind === "error";
        return (
          <div
            key={item.id}
            className={`toast toast-${item.kind}`}
            role={isError ? "alert" : "status"}
            aria-live={isError ? "assertive" : "polite"}
          >
            <span className="toast-badge" aria-hidden="true">
              {item.kind === "success" ? "OK" : item.kind === "error" ? "!" : "i"}
            </span>
            <span className="toast-message">{item.message}</span>
            <button
              type="button"
              className="toast-close"
              aria-label="Dismiss notification"
              onClick={() => dismissAlert(item.id)}
            >
              ×
            </button>
          </div>
        );
      })}
    </div>
  );
};
