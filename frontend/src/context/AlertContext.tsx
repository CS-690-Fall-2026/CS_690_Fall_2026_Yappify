import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";

export type AlertKind = "success" | "error" | "info";

export interface AlertItem {
  id: number;
  kind: AlertKind;
  message: string;
}

interface AlertContextValue {
  alerts: readonly AlertItem[];
  showSuccess: (message: string) => void;
  showError: (message: string) => void;
  showInfo: (message: string) => void;
  dismissAlert: (id: number) => void;
  clearAlerts: () => void;
}

const AlertContext = createContext<AlertContextValue | null>(null);

const AUTO_DISMISS_MS = 5000;

export const AlertProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const nextIdRef = useRef(1);
  const timersRef = useRef<Map<number, ReturnType<typeof setTimeout>>>(new Map());

  const dismissAlert = useCallback((id: number) => {
    const timer = timersRef.current.get(id);
    if (timer !== undefined) {
      clearTimeout(timer);
      timersRef.current.delete(id);
    }
    setAlerts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushAlert = useCallback(
    (kind: AlertKind, message: string) => {
      const id = nextIdRef.current++;
      setAlerts((prev) => [...prev.slice(-4), { id, kind, message }]);
      const timer = setTimeout(() => {
        timersRef.current.delete(id);
        setAlerts((prev) => prev.filter((item) => item.id !== id));
      }, AUTO_DISMISS_MS);
      timersRef.current.set(id, timer);
    },
    [],
  );

  const showSuccess = useCallback((message: string) => pushAlert("success", message), [pushAlert]);
  const showError = useCallback((message: string) => pushAlert("error", message), [pushAlert]);
  const showInfo = useCallback((message: string) => pushAlert("info", message), [pushAlert]);

  const clearAlerts = useCallback(() => {
    for (const timer of timersRef.current.values()) {
      clearTimeout(timer);
    }
    timersRef.current.clear();
    setAlerts([]);
  }, []);

  const value = useMemo<AlertContextValue>(
    () => ({ alerts, showSuccess, showError, showInfo, dismissAlert, clearAlerts }),
    [alerts, showSuccess, showError, showInfo, dismissAlert, clearAlerts],
  );

  return <AlertContext.Provider value={value}>{children}</AlertContext.Provider>;
};

export function useAlerts(): AlertContextValue {
  const ctx = useContext(AlertContext);
  if (!ctx) {
    throw new Error("useAlerts must be used within an AlertProvider");
  }
  return ctx;
}
